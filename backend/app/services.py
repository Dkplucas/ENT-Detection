import os
import time
import logging
from datetime import datetime
from queue import Empty, Queue
from typing import AsyncGenerator

import requests
import spacy
from tenacity import retry, stop_after_attempt, wait_exponential
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail
from sqlmodel import select
from .database import get_session
from .models import Assessment, Item, ItemCreate, Source
from .pipeline import classify_text

logger = logging.getLogger(__name__)
EVENT_QUEUE: Queue[str] = Queue()


def run_collectors() -> None:
    """Run all social media collectors."""
    collectors = [
        ('reddit', collect_reddit),
        ('youtube', collect_youtube),
    ]

    for name, collector in collectors:
        try:
            count = 0
            new_count = 0
            for item in collector():
                if _save_item(item):
                    new_count += 1
                count += 1
            logger.info('Collection completed', extra={'source': name, 'items_found': count, 'items_saved': new_count})
        except Exception as e:
            logger.error('Collection failed', extra={'source': name, 'error': str(e)}, exc_info=True)


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
def collect_reddit():
    terms = os.getenv('REDDIT_TERMS', '').split(',')
    headers = {'User-Agent': 'ENTTrendDetection/1.0'}
    for term in terms:
        term = term.strip()
        if not term:
            continue
        try:
            params = {'q': term, 'sort': 'new', 'limit': 10, 'type': 'link'}
            response = requests.get('https://www.reddit.com/search.json', params=params, headers=headers, timeout=10)
            if response.status_code != 200:
                logger.warning('Reddit API returned non-200 status', extra={'status': response.status_code, 'term': term})
                continue
            data = response.json()
            for child in data.get('data', {}).get('children', []):
                post = child['data']
                yield ItemCreate(
                    source=Source.reddit,
                    external_id=post['id'],
                    title=post.get('title', ''),
                    text=post.get('selftext', ''),
                    author=post.get('author'),
                    url='https://reddit.com' + post.get('permalink', ''),
                    published_at=datetime.utcfromtimestamp(post.get('created_utc', 0)),
                )
        except requests.Timeout:
            logger.warning('Reddit timeout', extra={'term': term})
        except requests.RequestException as e:
            logger.error('Reddit request error', extra={'term': term, 'error': str(e)})


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=10))
def collect_youtube():
    terms = os.getenv('YOUTUBE_SEARCH_TERMS', '').split(',')
    api_key = os.getenv('YOUTUBE_API_KEY', '')
    for term in terms:
        term = term.strip()
        if not term:
            continue
        try:
            if api_key:
                params = {'part': 'snippet', 'type': 'video', 'q': term, 'maxResults': 10, 'key': api_key}
                response = requests.get('https://www.googleapis.com/youtube/v3/search', params=params, timeout=10)
                if response.status_code != 200:
                    logger.warning('YouTube API returned non-200 status', extra={'status': response.status_code, 'term': term})
                    continue
                for item in response.json().get('items', []):
                    video_id = item['id'].get('videoId')
                    if not video_id:
                        continue
                    snippet = item['snippet']
                    yield ItemCreate(
                        source=Source.youtube,
                        external_id=video_id,
                        title=snippet.get('title', ''),
                        text=snippet.get('description', ''),
                        author=snippet.get('channelTitle'),
                        url=f'https://www.youtube.com/watch?v={video_id}',
                        published_at=datetime.fromisoformat(snippet.get('publishedAt', '').replace('Z', '+00:00')) if snippet.get('publishedAt') else datetime.utcnow(),
                    )
            else:
                logger.info('YouTube API key not set, using fallback')
                search_url = 'https://www.youtube.com/results'
                yield ItemCreate(
                    source=Source.youtube,
                    external_id=f'youtube-{term}-{int(time.time())}',
                    title=f'YouTube search result for {term}',
                    text=term,
                    author='YouTube Search',
                    url=f'{search_url}?search_query={term}',
                    published_at=datetime.utcnow(),
                )
        except requests.Timeout:
            logger.warning('YouTube timeout', extra={'term': term})
        except requests.RequestException as e:
            logger.error('YouTube request error', extra={'term': term, 'error': str(e)})



def _save_item(item: ItemCreate) -> bool:
    with get_session() as session:
        exists = session.exec(
            select(Item).where((Item.external_id == item.external_id) & (Item.source == item.source))
        ).first()
        if exists:
            return False
        db_item = Item.from_orm(item)
        session.add(db_item)
        session.commit()
        session.refresh(db_item)
        EVENT_QUEUE.put(f'data: New item collected: {db_item.source} {db_item.external_id}\n\n')
        return True


def assess_pending() -> None:
    """Assess all pending items using LangGraph pipeline."""
    try:
        from .pipeline_integration import get_pipeline_integrator

        integrator = get_pipeline_integrator()
        results = integrator.assess_pending_items()

        logger.info(
            'Assessment completed',
            extra={
                'processed': results['processed'],
                'alerts': results['alerts_sent'],
                'errors': results['errors'],
            }
        )

    except ImportError:
        logger.warning('LangGraph not available, falling back to simple classification')
        _assess_pending_fallback()
    except Exception as e:
        logger.error('Assessment job failed', exc_info=True)
        raise


def _assess_pending_fallback() -> None:
    """Fallback assessment using simple LLM classification."""
    try:
        nlp = spacy.load('en_core_web_sm')
    except Exception as e:
        logger.error('Failed to load spaCy model', exc_info=True)
        raise

    with get_session() as session:
        try:
            pending = session.exec(select(Item).where(Item.classification == None)).all()
            logger.info('Assessment started (fallback)', extra={'pending_count': len(pending)})

            for item in pending:
                try:
                    text = f'{item.title}\n{item.text}'
                    label, probability, harmful = classify_text(nlp, text)

                    item.classification = label
                    item.score = probability
                    item.harmful = harmful
                    item.assessed_at = datetime.utcnow()
                    session.add(item)

                    assessment = Assessment(item_id=item.id, label=label, probability=probability)
                    session.add(assessment)
                    session.commit()

                    logger.info('Item assessed', extra={
                        'item_id': item.id,
                        'source': item.source,
                        'label': label,
                        'score': probability,
                        'harmful': harmful
                    })

                    if harmful and not item.alert_sent:
                        try:
                            _send_alert(item)
                            item.alert_sent = True
                            session.add(item)
                            session.commit()
                            logger.info('Alert sent', extra={'item_id': item.id})
                        except Exception as e:
                            logger.error('Alert sending failed', extra={'item_id': item.id, 'error': str(e)})

                    EVENT_QUEUE.put(f'data: Item assessed: {item.id} label={label} score={probability:.2f}\n\n')
                except Exception as e:
                    logger.error('Item assessment failed', extra={'item_id': item.id, 'error': str(e)}, exc_info=True)
                    continue

            logger.info('Assessment completed (fallback)', extra={'processed_count': len(pending)})
        except Exception as e:
            logger.error('Assessment job failed', exc_info=True)


def _send_alert(item: Item) -> bool:
    """Send email alert for harmful item detection."""
    from .config import settings

    if not settings.sendgrid_api_key or not settings.report_recipients:
        logger.debug('SendGrid not configured, skipping alert')
        return False

    recipients = [r.strip() for r in settings.report_recipients.split(',') if r.strip()]
    if not recipients:
        logger.warning('No valid recipients configured for alerts')
        return False

    try:
        html_content = f"""
        <h2>Harmful Pediatric ENT Trend Detected</h2>
        <p><strong>Source:</strong> {item.source}</p>
        <p><strong>Title:</strong> {item.title}</p>
        <p><strong>Content:</strong> {item.text[:500]}</p>
        <p><strong>URL:</strong> <a href="{item.url}">{item.url}</a></p>
        <p><strong>Classification:</strong> {item.classification}</p>
        <p><strong>Confidence:</strong> {item.score:.2%}</p>
        <p><em>Time: {datetime.utcnow().isoformat()}</em></p>
        """

        message = Mail(
            from_email=settings.sendgrid_sender,
            to_emails=recipients,
            subject=f'[ALERT] Harmful Pediatric ENT Content: {item.title[:60]}',
            html_content=html_content,
        )

        client = SendGridAPIClient(settings.sendgrid_api_key)
        client.send(message)
        logger.info('Alert email sent', extra={'item_id': item.id, 'recipients': len(recipients)})
        return True
    except Exception as e:
        logger.error('Failed to send alert email', extra={'item_id': item.id, 'error': str(e)}, exc_info=True)
        return False


async def event_stream(request) -> AsyncGenerator[str, None]:
    while not await request.is_disconnected():
        try:
            event = EVENT_QUEUE.get(timeout=0.5)
            yield event
        except Empty:
            continue

import logging
from datetime import datetime
from fastapi import APIRouter, Depends, Request, HTTPException, Header
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, validator
from sqlmodel import Session, select

from . import services
from .database import get_session
from .models import Item, Assessment
from .config import settings
from .security import RequestContext, RequestLogger, InputValidator

logger = logging.getLogger(__name__)
api_router = APIRouter()


async def verify_api_key(x_api_key: str = Header(None)) -> str:
    """
    Verify API key for restricted endpoints.

    Raises:
        HTTPException: 403 if API key is required but missing/invalid, 400 if malformed
    """
    # If no API key is configured, allow access
    if not settings.api_key:
        return x_api_key

    # API key is required
    if not x_api_key:
        logger.warning(
            'API key missing',
            extra={'endpoint': 'verify_api_key', 'status': 'missing'}
        )
        raise HTTPException(
            status_code=403,
            detail='API key required (X-API-Key header)'
        )

    # Validate key format
    from .security import APIKeyValidator
    if not APIKeyValidator.validate_key_format(x_api_key):
        logger.warning(
            'API key invalid format',
            extra={'endpoint': 'verify_api_key', 'status': 'invalid_format'}
        )
        raise HTTPException(
            status_code=400,
            detail='Invalid API key format'
        )

    # Check key
    if x_api_key != settings.api_key:
        logger.warning(
            'API key mismatch',
            extra={'endpoint': 'verify_api_key', 'status': 'mismatch'}
        )
        raise HTTPException(
            status_code=403,
            detail='Invalid API key'
        )

    return x_api_key


class ItemQuery(BaseModel):
    """Query parameters for item listing."""
    limit: int = Field(default=50, ge=1, le=1000)
    offset: int = Field(default=0, ge=0, le=1000000)

    @validator('limit')
    def validate_limit(cls, v):
        return InputValidator.validate_limit(v)

    @validator('offset')
    def validate_offset(cls, v):
        return InputValidator.validate_offset(v)


@api_router.get('/items')
def list_items(query: ItemQuery = Depends(), session: Session = Depends(get_session)):
    """List recently collected items with pagination."""
    try:
        request_id = RequestContext.get_request_id()
        items = session.exec(
            select(Item)
            .offset(query.offset)
            .limit(query.limit)
            .order_by(Item.created_at.desc())
        ).all()

        logger.info(
            'Items retrieved',
            extra={
                'request_id': request_id,
                'count': len(items),
                'limit': query.limit,
                'offset': query.offset,
            }
        )
        return items

    except Exception as e:
        logger.error('Failed to list items', extra={'error': str(e)}, exc_info=True)
        raise HTTPException(status_code=500, detail='Failed to retrieve items')


@api_router.post('/collect')
def collect_once(api_key: str = Depends(verify_api_key)):
    """Manually trigger data collection from all sources (requires API key)."""
    try:
        request_id = RequestContext.get_request_id()
        logger.info('Manual collection triggered', extra={'request_id': request_id})

        services.run_collectors()

        return {
            'status': 'collection started',
            'message': 'Collection jobs queued',
            'request_id': request_id
        }

    except Exception as e:
        logger.error('Collection failed', extra={'error': str(e)}, exc_info=True)
        raise HTTPException(status_code=500, detail='Collection failed')


@api_router.get('/assess')
def assess_items(api_key: str = Depends(verify_api_key)):
    """Manually trigger assessment of pending items (requires API key)."""
    try:
        request_id = RequestContext.get_request_id()
        logger.info('Manual assessment triggered', extra={'request_id': request_id})

        services.assess_pending()

        return {
            'status': 'assessment started',
            'message': 'Assessment jobs queued',
            'request_id': request_id
        }

    except Exception as e:
        logger.error('Assessment failed', extra={'error': str(e)}, exc_info=True)
        raise HTTPException(status_code=500, detail='Assessment failed')


@api_router.get('/reports')
def list_reports(query: ItemQuery = Depends(), session: Session = Depends(get_session)):
    """List assessment results with pagination."""
    try:
        request_id = RequestContext.get_request_id()
        assessments = session.exec(
            select(Assessment)
            .offset(query.offset)
            .limit(query.limit)
            .order_by(Assessment.created_at.desc())
        ).all()

        logger.info(
            'Assessments retrieved',
            extra={
                'request_id': request_id,
                'count': len(assessments),
                'limit': query.limit,
                'offset': query.offset,
            }
        )
        return assessments

    except Exception as e:
        logger.error('Failed to list reports', extra={'error': str(e)}, exc_info=True)
        raise HTTPException(status_code=500, detail='Failed to retrieve assessments')


@api_router.get('/alerts')
def alerts_stream(request: Request, api_key: str = Header(None)):
    """SSE stream of real-time alerts. EventSource cannot send custom headers, so API key is not enforced."""
    try:
        request_id = RequestContext.get_request_id()

        logger.info(
            'SSE stream opened',
            extra={'request_id': request_id, 'client_ip': request.client.host if request.client else 'unknown'}
        )

        return StreamingResponse(
            services.event_stream(request),
            media_type='text/event-stream',
            headers={
                'Cache-Control': 'no-cache',
                'Connection': 'keep-alive',
                'X-Request-ID': request_id,
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error('SSE stream error', extra={'error': str(e)}, exc_info=True)
        raise HTTPException(status_code=500, detail='Stream initialization failed')


@api_router.post('/test-alert')
def test_alert(api_key: str = Depends(verify_api_key)):
    """Send test email alert to verify SendGrid configuration (requires API key)."""
    try:
        request_id = RequestContext.get_request_id()
        logger.info('Test alert requested', extra={'request_id': request_id})

        test_item = Item(
            id=999999,
            source='reddit',
            external_id='test-alert',
            title='TEST: Pediatric ENT Alert System',
            text='This is a test alert from the ENT monitoring system.',
            url='https://example.com/test',
            classification='harmful',
            score=0.99,
            harmful=True,
            created_at=datetime.utcnow(),
        )

        success = services._send_alert(test_item)

        if success:
            logger.info('Test alert sent successfully', extra={'request_id': request_id})
            return {'status': 'success', 'message': 'Test alert sent', 'request_id': request_id}
        else:
            raise HTTPException(status_code=500, detail='Failed to send test alert')

    except HTTPException:
        raise
    except Exception as e:
        logger.error('Test alert failed', extra={'error': str(e)}, exc_info=True)
        raise HTTPException(status_code=500, detail='Test alert failed')

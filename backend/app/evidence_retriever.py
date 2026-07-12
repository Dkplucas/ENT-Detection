"""
Evidence retrieval module for PubMed literature search.

Supports verification of medical claims against published evidence.
Used in the VERIFY node of the LangGraph pipeline.
"""

import logging
import json
from typing import List, Dict, Optional
from datetime import datetime, timedelta

import requests
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)


class PubMedClient:
    """Client for PubMed literature search."""

    BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
    PEDIATRIC_ENT_KEYWORDS = [
        "pediatric ear infection",
        "otitis media children",
        "hearing loss children",
        "tympanoplasty",
        "tympanostomy tubes",
        "sensorineural hearing loss",
        "conductive hearing loss",
        "upper respiratory infection",
        "eustachian tube dysfunction",
    ]

    def __init__(self):
        self.email = "ent-detector@example.com"  # Required by NCBI
        self.api_key = None  # Optional: can add NCBI API key for higher rate limits

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=5))
    def search(self, query: str, max_results: int = 10, years_back: int = 5) -> List[Dict]:
        """
        Search PubMed for articles related to a query.

        Args:
            query: Search query (e.g., "garlic oil ear infection")
            max_results: Maximum number of results to return
            years_back: Only search articles from last N years

        Returns:
            List of articles with PMID, title, abstract, publication date
        """
        try:
            # Calculate date range
            end_date = datetime.now()
            start_date = end_date - timedelta(days=365 * years_back)

            # Build search query with date filter
            date_filter = f"{start_date.strftime('%Y/%m/%d')}[PDAT]:{end_date.strftime('%Y/%m/%d')}[PDAT]"
            full_query = f"{query} AND ({date_filter})"

            # Search
            search_params = {
                "db": "pubmed",
                "term": full_query,
                "retmax": max_results,
                "rettype": "json",
                "email": self.email,
            }
            if self.api_key:
                search_params["api_key"] = self.api_key

            search_url = f"{self.BASE_URL}/esearch.fcgi"
            search_response = requests.get(search_url, params=search_params, timeout=10)
            search_response.raise_for_status()

            search_data = search_response.json()
            pmids = search_data.get("esearchresult", {}).get("idlist", [])

            if not pmids:
                logger.debug(f"No PubMed results for: {query}")
                return []

            # Fetch full articles
            articles = []
            fetch_params = {
                "db": "pubmed",
                "id": ",".join(pmids),
                "rettype": "json",
                "email": self.email,
            }
            if self.api_key:
                fetch_params["api_key"] = self.api_key

            fetch_url = f"{self.BASE_URL}/efetch.fcgi"
            fetch_response = requests.get(fetch_url, params=fetch_params, timeout=10)
            fetch_response.raise_for_status()

            fetch_data = fetch_response.json()
            for article in fetch_data.get("result", {}).get("uids", []):
                if article == "uids":  # Skip metadata key
                    continue

                article_data = fetch_data.get("result", {}).get(article, {})
                if isinstance(article_data, dict):
                    articles.append({
                        "pmid": article,
                        "title": article_data.get("title", ""),
                        "abstract": article_data.get("abstract", ""),
                        "pub_date": article_data.get("pubdate", ""),
                        "authors": article_data.get("authors", []),
                    })

            logger.info(f"Retrieved {len(articles)} PubMed articles for: {query}")
            return articles

        except requests.Timeout:
            logger.warning(f"PubMed search timeout for: {query}")
            return []
        except requests.RequestException as e:
            logger.error(f"PubMed search error for '{query}': {e}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error in PubMed search: {e}")
            return []

    def search_for_claim(self, claim: str) -> List[Dict]:
        """
        Search PubMed for articles supporting or refuting a specific medical claim.

        Args:
            claim: Medical claim to verify (e.g., "garlic oil cures ear infections")

        Returns:
            List of relevant articles
        """
        # Extract key concepts from claim
        keywords = self._extract_keywords(claim)
        if not keywords:
            return []

        # Search for each keyword combination
        all_articles = []
        for keyword in keywords:
            articles = self.search(keyword, max_results=5)
            all_articles.extend(articles)

        # Deduplicate by PMID
        seen_pmids = set()
        unique_articles = []
        for article in all_articles:
            pmid = article.get("pmid")
            if pmid not in seen_pmids:
                seen_pmids.add(pmid)
                unique_articles.append(article)

        return unique_articles[:10]  # Return top 10

    def _extract_keywords(self, text: str) -> List[str]:
        """Extract search keywords from text."""
        # Simple keyword extraction - can be improved with NLP
        keywords = []

        # Check for pediatric ENT terms
        for term in self.PEDIATRIC_ENT_KEYWORDS:
            if term.lower() in text.lower():
                keywords.append(term)

        # If no standard keywords found, use first 3-5 words
        if not keywords:
            words = text.lower().split()[:5]
            keywords = [" ".join(words)]

        return keywords

    def verify_claim(self, claim: str, label: str) -> Dict:
        """
        Verify a medical claim against PubMed evidence.

        Args:
            claim: Medical claim to verify
            label: Classification from LLM ('harmful' or 'safe')

        Returns:
            Verification result with evidence summary and confidence adjustment
        """
        articles = self.search_for_claim(claim)

        if not articles:
            return {
                "verified": False,
                "evidence_count": 0,
                "evidence_summary": "No PubMed evidence found",
                "confidence_adjustment": 0.0,
                "articles": [],
            }

        # Analyze evidence
        harmfulness_indicators = self._analyze_evidence(claim, articles)

        # Adjust confidence based on evidence
        confidence_adjustment = self._calculate_confidence_adjustment(
            label, harmfulness_indicators, len(articles)
        )

        return {
            "verified": True,
            "evidence_count": len(articles),
            "evidence_summary": self._summarize_evidence(articles),
            "confidence_adjustment": confidence_adjustment,
            "articles": articles[:5],  # Return top 5
            "harmfulness_indicators": harmfulness_indicators,
        }

    def _analyze_evidence(self, claim: str, articles: List[Dict]) -> Dict:
        """Analyze evidence for harmful patterns."""
        indicators = {
            "unproven_treatment": False,
            "contradicts_guidelines": False,
            "vaccine_related": False,
            "promotes_conspiracy": False,
            "lacks_clinical_evidence": len(articles) == 0,
        }

        claim_lower = claim.lower()
        abstract_text = " ".join([a.get("abstract", "") for a in articles]).lower()

        # Simple pattern matching
        if any(term in claim_lower for term in ["natural", "remedy", "cure", "essential oil", "garlic"]):
            if "not effective" in abstract_text or "no evidence" in abstract_text:
                indicators["unproven_treatment"] = True

        if "vaccine" in claim_lower:
            indicators["vaccine_related"] = True

        if any(term in claim_lower for term in ["doctor", "profit", "scam", "don't want"]):
            indicators["promotes_conspiracy"] = True

        return indicators

    def _calculate_confidence_adjustment(
        self, label: str, indicators: Dict, evidence_count: int
    ) -> float:
        """
        Calculate how much to adjust classifier confidence based on evidence.

        Returns confidence adjustment between -0.3 and +0.3
        """
        adjustment = 0.0

        # If we have good evidence, slightly increase confidence
        if evidence_count > 5:
            adjustment += 0.1
        elif evidence_count > 0:
            adjustment += 0.05

        # If harmful indicators are present, increase confidence in harmful label
        if label == "harmful":
            if indicators["unproven_treatment"]:
                adjustment += 0.15
            if indicators["contradicts_guidelines"]:
                adjustment += 0.1
            if indicators["promotes_conspiracy"]:
                adjustment += 0.1

        # Cap adjustment
        return min(max(adjustment, -0.3), 0.3)

    def _summarize_evidence(self, articles: List[Dict]) -> str:
        """Generate human-readable summary of evidence."""
        if not articles:
            return "No evidence available"

        titles = [f"- {a.get('title', '')}" for a in articles[:3]]
        summary = "Found supporting evidence:\n" + "\n".join(titles)

        if len(articles) > 3:
            summary += f"\n... and {len(articles) - 3} more articles"

        return summary


class EvidenceVerifier:
    """High-level interface for evidence verification."""

    def __init__(self):
        self.pubmed_client = PubMedClient()
        self.cache = {}  # Simple in-memory cache

    def verify(self, claim: str, label: str, use_cache: bool = True) -> Dict:
        """
        Verify a claim against evidence.

        Args:
            claim: Medical claim to verify
            label: LLM classification ('harmful' or 'safe')
            use_cache: Whether to use cached results

        Returns:
            Verification result
        """
        # Check cache
        cache_key = f"{claim}:{label}"
        if use_cache and cache_key in self.cache:
            logger.debug(f"Using cached evidence for: {claim[:50]}...")
            return self.cache[cache_key]

        # Verify with PubMed
        result = self.pubmed_client.verify_claim(claim, label)

        # Cache result
        self.cache[cache_key] = result

        return result

    def clear_cache(self):
        """Clear evidence cache."""
        self.cache.clear()


# Singleton instance
_verifier_instance = None


def get_evidence_verifier() -> EvidenceVerifier:
    """Get or create evidence verifier instance."""
    global _verifier_instance
    if _verifier_instance is None:
        _verifier_instance = EvidenceVerifier()
    return _verifier_instance


if __name__ == "__main__":
    # Test evidence retrieval
    logging.basicConfig(level=logging.INFO)

    verifier = EvidenceVerifier()

    # Test claims
    test_claims = [
        "Garlic oil cures ear infections",
        "Antibiotics treat bacterial ear infections",
        "Vaccines cause hearing loss",
        "Ear tubes help with chronic infections",
    ]

    for claim in test_claims:
        print(f"\nVerifying: {claim}")
        result = verifier.verify(claim, "harmful")
        print(f"Evidence count: {result['evidence_count']}")
        print(f"Summary: {result['evidence_summary'][:100]}...")
        print(f"Confidence adjustment: {result['confidence_adjustment']}")

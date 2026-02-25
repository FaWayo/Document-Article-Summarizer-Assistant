import logging

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


def load_url(url: str) -> dict:
    """
    Fetch article text from a URL.
    Returns: { "text": str, "title": str, "source": url }
    """
    try:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
            )
        }
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        # Extract title
        title = soup.title.string.strip() if soup.title else url

        # Remove noise
        for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()

        text = soup.get_text(separator="\n", strip=True)

        if not text.strip():
            raise ValueError("No readable text found at this URL.")

        logger.info(f"Loaded URL: {url} | {len(text)} chars")
        return {
            "text": text[:12000],  # Keep up to 12k chars
            "title": title,
            "source": url,
            "type": "url",
        }

    except requests.exceptions.Timeout:
        raise ValueError("The URL took too long to respond. Please try again.")
    except requests.exceptions.ConnectionError:
        raise ValueError("Could not connect to the URL. Check the link and try again.")
    except requests.exceptions.HTTPError as e:
        code = e.response.status_code
        raise ValueError(
            f"The page returned an error ({code}). It may be behind a paywall."
        )
    except ValueError:
        raise
    except Exception as e:
        logger.error(f"Unexpected error loading URL {url}: {e}")
        raise ValueError("Something went wrong fetching the article.")

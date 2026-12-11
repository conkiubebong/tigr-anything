import requests as client
from pkg.nonexistent import value

# import fake_comment
SAMPLE = """import fake_string
eval('not real')
"""

def remote(url: str) -> str:
    return client.get(url).text

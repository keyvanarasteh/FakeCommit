import requests

def check_sqli(url):
    payloads = ["'", "--", "OR 1=1"]
    for p in payloads:
        if 'error' in requests.get(url + p).text.lower():
            return True

"""Close explicit resolving issues after their fixing PR lands in develop."""
import json
import os
from pathlib import Path
import re
import urllib.request

REFERENCE = re.compile(
    r"^ {0,3}(?:close[sd]?|fix(?:es|ed)?|resolve[sd]?)\s*:?[ \t]+"
    r"(?:(?P<repo>[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+))?#(?P<number>[1-9][0-9]{0,9})[ \t]*\.?$",
    re.IGNORECASE,
)


def resolving_issues(body, repository):
    body = re.sub(r"<!--.*?(?:-->|\Z)", "", body or "", flags=re.DOTALL)
    found = set()
    fence = None
    for line in body.splitlines():
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if marker:
            text, tail = marker.groups()
            if fence is None:
                fence = text
            elif text[0] == fence[0] and len(text) >= len(fence) and not tail.strip():
                fence = None
            continue
        if fence is not None:
            continue
        match = REFERENCE.fullmatch(line)
        if match and (match['repo'] is None or match['repo'].lower() == repository.lower()):
            found.add(int(match['number']))
    return sorted(found)


class GitHub:
    def __init__(self, token, api_url):
        self.token = token
        self.api_url = api_url.rstrip('/')

    def request(self, method, path, payload=None):
        request = urllib.request.Request(
            self.api_url + path,
            data=json.dumps(payload).encode() if payload is not None else None,
            method=method,
            headers={'Authorization': 'Bearer ' + self.token,
                     'Accept': 'application/vnd.github+json',
                     'Content-Type': 'application/json',
                     'X-GitHub-Api-Version': '2022-11-28'},
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)

    def pages(self, path):
        for page in range(1, 10000):
            rows = self.request('GET', path + f'?per_page=100&page={page}')
            yield from rows
            if len(rows) < 100:
                return
        raise RuntimeError('GitHub pagination exceeded its bound')


def close_linked_issues(event, repository, api):
    if (event.get('ref') != 'refs/heads/develop' or event.get('deleted')
            or event.get('forced') or event.get('before') == '0' * 40):
        return []
    if event['repository']['full_name'].lower() != repository.lower():
        raise ValueError('Push repository does not match workflow repository')
    before, after = event['before'], event['after']
    if not all(re.fullmatch(r'[0-9a-f]{40}', sha) for sha in [before, after]):
        raise ValueError('Expected full push commit identifiers')
    commits = set()
    for page in range(1, 10000):
        comparison = api.request('GET', f'/repos/{repository}/compare/{before}...{after}?per_page=100&page={page}')
        rows = comparison['commits']
        commits.update(row['sha'] for row in rows)
        if len(rows) < 100:
            break
    else:
        raise RuntimeError('Push comparison exceeded its pagination bound')
    commits.add(after)
    merged = {}
    for sha in sorted(commits):
        for pull in api.pages(f'/repos/{repository}/commits/{sha}/pulls'):
            if (pull.get('merged_at') and pull['base']['ref'] == 'develop'
                    and pull['base']['repo']['full_name'].lower() == repository.lower()
                    and pull.get('merge_commit_sha') in commits):
                merged[pull['number']] = pull
    closed = []
    for number, pull in sorted(merged.items()):
        for issue in resolving_issues(pull.get('body'), repository):
            path = f'/repos/{repository}/issues/{issue}'
            state = api.request('GET', path)
            if state['state'] != 'open' or 'pull_request' in state:
                continue
            api.request('POST', path + '/comments', {
                'body': f'Resolved by #{number}, merged into `develop`.\n\nhttps://github.com/{repository}/pull/{number}'
            })
            api.request('PATCH', path, {'state': 'closed', 'state_reason': 'completed'})
            closed.append(issue)
            print(f'Closed issue #{issue} resolved by PR #{number}', flush=True)
    return closed


def main():
    event = json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text(encoding='utf-8'))
    api = GitHub(os.environ['GH_TOKEN'], os.environ.get('GITHUB_API_URL', 'https://api.github.com'))
    close_linked_issues(event, os.environ['GITHUB_REPOSITORY'], api)


if __name__ == '__main__':
    main()

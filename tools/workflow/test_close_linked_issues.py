import unittest
from close_linked_issues import close_linked_issues, resolving_issues

REPO = 'ineedbots/lc-headless'
BEFORE, AFTER = 'a' * 40, 'b' * 40


def pull(number=191, body='Resolves: #190'):
    return {'number': number, 'body': body, 'merged_at': '2026-12-27T00:00:00Z',
            'merge_commit_sha': AFTER, 'base': {'ref': 'develop', 'repo': {'full_name': REPO}}}


def event():
    return {'ref': 'refs/heads/develop', 'before': BEFORE, 'after': AFTER,
            'repository': {'full_name': REPO}, 'forced': False, 'deleted': False}


class FakeAPI:
    def __init__(self, pulls=None, issues=None):
        self.pulls = pulls if pulls is not None else [pull()]
        self.issues = issues or {190: {'state': 'open'}}
        self.calls = []
        self.compare_pages = [[{'sha': AFTER}]]

    def pages(self, path):
        self.calls.append(('PAGES', path, None))
        return iter(self.pulls)

    def request(self, method, path, payload=None):
        self.calls.append((method, path, payload))
        if '/compare/' in path:
            page = int(path.rsplit('=', 1)[1])
            return {'commits': self.compare_pages[page - 1]}
        issue = int(path.split('/issues/')[1].split('/')[0])
        if method == 'GET':
            return self.issues[issue]
        if method == 'PATCH':
            self.issues[issue].update(payload)
        return {}


class ReferenceTests(unittest.TestCase):
    def test_supported_keywords_and_same_repository_qualification(self):
        body = '\n'.join(['Closes #1', 'CLOSED: #2', 'Fix #3', 'fixes #4', 'Fixed: #5',
                          'Resolve #6', 'Resolves: #7', 'Resolved #8',
                          'Resolves: INEEDBOTS/lc-headless#9', 'Resolves: #1'])
        self.assertEqual(resolving_issues(body, REPO), list(range(1, 10)))

    def test_partial_prose_quotes_code_and_external_references_are_not_closures(self):
        body = '\n'.join(['Refs: #1', 'This fixes #2', '> Fixes #3', '    Fixes #4',
                          'Fixes other/repo#5', '```text', 'Fixes #6', '```',
                          '~~~', 'Closes #7', '~~~', '<!--\nResolves #8\n-->',
                          '- Resolves #9', '`Fixes #10`', 'Resolves #0', 'Fixes #11 trailing prose'])
        self.assertEqual(resolving_issues(body, REPO), [])
        self.assertEqual(resolving_issues(None, REPO), [])

    def test_unclosed_comments_and_fences_do_not_activate_examples(self):
        self.assertEqual(resolving_issues('<!--\nFixes #1', REPO), [])
        self.assertEqual(resolving_issues('```text\nFixes #1', REPO), [])

    def test_all_fourteen_current_pr_footers_are_supported(self):
        issues = [190] + list(range(192, 205))
        self.assertEqual(resolving_issues('\n'.join(f'Resolves: #{n}' for n in issues), REPO), issues)

    def test_a_short_or_different_fence_does_not_end_a_code_example(self):
        self.assertEqual(resolving_issues('````python\n```\nFixes #1\n~~~\nFixes #2\n````\nFixes #3', REPO), [3])


class ClosureTests(unittest.TestCase):
    def test_merged_pr_closes_only_explicit_open_issues_and_records_the_pr(self):
        api = FakeAPI([pull(body='Resolves: #190\nRefs: #192\nFixes: #193')],
                      {190: {'state': 'open'}, 193: {'state': 'open'}})
        self.assertEqual(close_linked_issues(event(), REPO, api), [190, 193])
        patches = [call for call in api.calls if call[0] == 'PATCH']
        self.assertEqual(len(patches), 2)
        self.assertTrue(all(call[2] == {'state': 'closed', 'state_reason': 'completed'} for call in patches))
        comments = [call[2]['body'] for call in api.calls if call[0] == 'POST']
        self.assertTrue(all('/pull/191' in body for body in comments))
        self.assertEqual(close_linked_issues(event(), REPO, api), [])

    def test_unmerged_wrong_base_or_old_merge_cannot_close_anything(self):
        for field, value in [('merged_at', None), ('merge_commit_sha', BEFORE)]:
            candidate = pull()
            candidate[field] = value
            api = FakeAPI([candidate])
            self.assertEqual(close_linked_issues(event(), REPO, api), [])
        candidate = pull()
        candidate['base']['ref'] = 'master'
        self.assertEqual(close_linked_issues(event(), REPO, FakeAPI([candidate])), [])
        candidate['base']['ref'] = 'develop'
        candidate['base']['repo']['full_name'] = 'other/repo'
        self.assertEqual(close_linked_issues(event(), REPO, FakeAPI([candidate])), [])

    def test_deleted_forced_other_branch_or_new_branch_pushes_do_nothing(self):
        for field, value in [('deleted', True), ('forced', True), ('ref', 'refs/heads/master'), ('before', '0' * 40)]:
            payload = event()
            payload[field] = value
            api = FakeAPI()
            self.assertEqual(close_linked_issues(payload, REPO, api), [])
            self.assertEqual(api.calls, [])

    def test_closed_issues_and_pull_request_numbers_are_ignored(self):
        api = FakeAPI([pull(body='Fixes #190\nFixes #191')],
                      {190: {'state': 'closed'}, 191: {'state': 'open', 'pull_request': {}}})
        self.assertEqual(close_linked_issues(event(), REPO, api), [])
        self.assertFalse(any(call[0] in ['POST', 'PATCH'] for call in api.calls))

    def test_multiple_commits_deduplicate_prs_and_comparison_pages_are_followed(self):
        api = FakeAPI()
        api.compare_pages = [[{'sha': f'{n:040x}'} for n in range(100)], [{'sha': AFTER}]]
        self.assertEqual(close_linked_issues(event(), REPO, api), [190])
        self.assertEqual(sum(call[0] == 'PATCH' for call in api.calls), 1)
        self.assertEqual(sum('/compare/' in call[1] for call in api.calls), 2)

    def test_direct_push_without_a_merged_pr_does_not_close_any_issue(self):
        api = FakeAPI([])
        self.assertEqual(close_linked_issues(event(), REPO, api), [])

    def test_repository_and_commit_identifiers_are_checked_before_api_requests(self):
        for field, value in [('after', 'untrusted/path'), ('repository', {'full_name': 'other/repo'})]:
            payload = event()
            payload[field] = value
            api = FakeAPI()
            with self.assertRaises(ValueError):
                close_linked_issues(payload, REPO, api)
            self.assertEqual(api.calls, [])


if __name__ == '__main__':
    unittest.main()

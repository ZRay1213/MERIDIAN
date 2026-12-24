"""The short path must never accept a candidate by itself."""
from unittest import TestCase, main
from unittest.mock import Mock

from incremental45 import feedback


def screen(status):
    return dict(status=status,drc={},shorts=[],gaps=[],elapsed_s=0)


class TestFeedback(TestCase):
    def test_reject_skips_both_tools(self):
        rec, rc, full = {}, Mock(), Mock()
        feedback(rec, lambda:screen('reject'), rc, full)
        rc.assert_not_called()
        full.assert_not_called()
        self.assertEqual(rec['decision'],'repair')

    def test_preview_cannot_approve(self):
        for rc, expected in [(None,False), (Mock(return_value={'exact':True}),True)]:
            rec = {}
            verify = Mock(return_value=False)
            feedback(rec,lambda:screen('escalate'),rc,verify)
            verify.assert_called_once()
            self.assertEqual(rec['decision'],'repair')
            self.assertEqual('preview' in rec,expected)

    def test_invalid_screen_escalates(self):
        for status in ('accept','',None):
            rec, verify = {},Mock(return_value=True)
            feedback(rec, lambda:screen(status), None,verify)
            self.assertEqual(rec['screen']['status'],'fallback')
            verify.assert_called_once()
            self.assertEqual(rec['decision'],'accepted')

    def test_missing_parent(self):
        rec = {}
        feedback(rec, lambda:screen('escalate'),Mock(side_effect=FileNotFoundError()),
                 Mock(return_value=True))
        self.assertEqual(rec['preview']['status'],'fallback')
        self.assertEqual(rec['decision'],'accepted')

    def test_audit_failure_never_passes(self):
        rec = {}
        with self.assertRaises(ValueError):
            feedback(rec,Mock(side_effect=RuntimeError()),None,
                     Mock(side_effect=ValueError('no evidence')))
        self.assertNotIn('decision',rec)


if __name__ == '__main__':
    main()

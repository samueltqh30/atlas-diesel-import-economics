import unittest
import warnings
from pathlib import Path

try:
    from streamlit.testing.v1 import AppTest
except Exception:   # streamlit not installed
    AppTest = None

# Streamlit's AppTest leaves a TemporaryDirectory for GC; that ResourceWarning is third-party noise, not ATLAS code.
warnings.filterwarnings('ignore', category=ResourceWarning, message='Implicitly cleaning up')

APP = str(Path(__file__).resolve().parent.parent / 'app/streamlit_app.py')


@unittest.skipIf(AppTest is None, 'streamlit not installed')
class AppSmoke(unittest.TestCase):
    def run_app(self):
        at = AppTest.from_file(APP, default_timeout=60)
        at.run()
        return at

    def test_landing_renders_without_exception_and_is_labelled_hypothetical(self):
        at = self.run_app()
        self.assertFalse(at.exception, at.exception)
        self.assertIn('HYPOTHETICAL', ' '.join(m.value for m in at.markdown))
        self.assertTrue(any('authorises committing capital' in (i.value or '') for i in at.info))

    def test_every_page_renders(self):
        at = self.run_app()
        for label in at.radio[0].options:
            at.radio[0].set_value(label).run()
            self.assertFalse(at.exception, (label, at.exception))

    def test_invalid_fx_shows_clear_error_not_traceback(self):
        at = self.run_app()
        at.text_input(key='in_fx_usd_per_aud').set_value('1.58').run()
        self.assertFalse(at.exception)
        self.assertTrue(any('reciprocal' in e.value for e in at.error))

    def test_deferred_without_assumption_is_refused_then_accepted(self):
        at = self.run_app()
        at.selectbox(key='in_gst_mode').set_value('GST_DEFERRED').run()
        self.assertTrue(any('ASSUMED' in e.value for e in at.error))
        at.checkbox(key='in_deferral_eligibility_assumed').check().run()
        self.assertFalse(at.error)

    def test_reset_restores_defaults(self):
        at = self.run_app()
        at.text_input(key='in_freight_usd_per_loaded_mt').set_value('55').run()
        at.button[0].click().run()
        self.assertEqual(at.text_input(key='in_freight_usd_per_loaded_mt').value, '20')


if __name__ == '__main__':
    unittest.main()

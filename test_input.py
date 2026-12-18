"""Windows input safety tests. Never type into a real foreground window."""
import unittest
from unittest.mock import patch

import engine


class DictationInputTests(unittest.TestCase):
    def test_notepad_uses_one_unicode_edit(self):
        with patch.object(engine, 'input_target', return_value=(100, 200)), \
                patch.object(engine, 'user') as api:
            api.SendMessageTimeoutW.return_value = 1
            text = 'Azərbaycan — Əə Ğğ İı Öö Şş Üü'
            self.assertTrue(engine.insert_text((100, 200), text))
            args = api.SendMessageTimeoutW.call_args.args
            self.assertEqual(args[:3], (200, 0xC2, 1))
            self.assertEqual(args[3].value, text)
            api.SendInput.assert_not_called()

    def test_changed_window_or_tab_blocks_insertion(self):
        with patch.object(engine, 'user') as api:
            for current in ((100, 201), (101, 200), (100, 0), (0, None)):
                with patch.object(engine, 'input_target', return_value=current):
                    self.assertFalse(engine.insert_text((100, 200), 'test'))
            api.SendMessageTimeoutW.assert_not_called()
            api.SendInput.assert_not_called()

    def test_missing_editor_does_not_type_into_notepad_menu(self):
        with patch.object(engine, 'user') as api, \
                patch.object(engine, 'input_target', return_value=(100, 0)):
            self.assertFalse(engine.insert_text((100, 0), 'test'))
            api.SendInput.assert_not_called()

    def test_timeout_does_not_retry(self):
        with patch.object(engine, 'input_target', return_value=(100, 200)), \
                patch.object(engine, 'user') as api:
            api.SendMessageTimeoutW.return_value = 0
            self.assertFalse(engine.insert_text((100, 200), 'test'))
            api.SendMessageTimeoutW.assert_called_once()
            api.SendInput.assert_not_called()


if __name__ == '__main__':
    unittest.main()

"""Unit test suite for anchor-prose-check."""

import unittest

from anchor_prose_check import check_pair, detect_lang


class TestAnchorProseCheck(unittest.TestCase):
    def test_01_informal_romanian_clean(self) -> None:
        orig = (
            "Salut! Sper că acest mesaj te găsește bine. Aș dori să îți aduc la cunoștință "
            "faptul că, din păcate, nu voi putea ajunge la întâlnirea noastră de mâine la ora 18:00, "
            "întrucât a intervenit o problemă neprevăzută la serviciu. Îmi cer scuze pentru eventualele "
            "neplăceri create și apreciez enorm înțelegerea ta. Te rog să îmi transmiți disponibilitatea "
            "ta pentru a reprograma pentru joia viitoare."
        )
        edited = (
            "Salut! Din păcate, nu mai pot ajunge mâine la 18:00, pentru că a apărut o problemă "
            "neprevăzută la serviciu. Îmi pare rău că te încurc și mulțumesc pentru înțelegere. "
            "Poți să reprogramăm pentru joia viitoare?"
        )
        errors, warnings = check_pair(orig, edited)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_02_formal_english_preserves_anchors(self) -> None:
        orig = (
            "Dear Sir or Madam, I hope this email finds you well. I am writing to formally bring "
            "to your attention the fact that, despite my previous correspondence on 14 October 2026, "
            "the refund of £420.50 under reference INV-88412 has still not been received in my account. "
            "It is important to note that this significant delay is causing unnecessary inconvenience. "
            "I would kindly like to request that you look into this matter at your earliest convenience "
            "and provide written confirmation of when the payment will be processed. Thank you in advance "
            "for your cooperation and understanding."
        )
        edited = (
            "Dear Sir or Madam,\n\n"
            "I am following up on my correspondence of 14 October 2026 regarding the refund of £420.50 "
            "(reference INV-88412). The payment has still not reached my account.\n\n"
            "Because of this delay, please check the status of the refund and confirm in writing when "
            "it will be paid.\n\nThank you."
        )
        errors, warnings = check_pair(orig, edited)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_03_suspicion_preserved(self) -> None:
        orig = (
            "Este necesar să menționez faptul că, având în vedere discrepanțele identificate în "
            "raportul din 3 noiembrie, există indicii care mă fac să bănuiesc că factura nr. 104 "
            "ar fi putut fi modificată după aprobarea inițială. Cu toate acestea, la momentul actual "
            "nu dispun de o confirmare concretă în acest sens și solicit clarificarea situației "
            "înainte de a trage orice concluzie."
        )
        edited = (
            "Din cauza diferențelor apărute în raportul din 3 noiembrie, bănuiesc că factura nr. 104 "
            "ar fi putut fi modificată după aprobarea inițială. Nu am însă o confirmare în acest sens, "
            "așa că cer clarificarea situației înainte de a trage vreo concluzie."
        )
        errors, warnings = check_pair(orig, edited)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_04_catches_certainty_inflation(self) -> None:
        orig = (
            "Există indicii care mă fac să bănuiesc că factura nr. 104 din 3 noiembrie "
            "ar fi putut fi modificată după aprobare."
        )
        bad = "Raportul din 3 noiembrie arată clar că factura nr. 104 a fost falsificată ilegal după aprobare."
        errors, _ = check_pair(orig, bad)
        self.assertGreaterEqual(len(errors), 1)

    def test_05_catches_altered_amount_and_date(self) -> None:
        orig = "The refund of £420.50 from 14 October 2026 under INV-88412 has not arrived."
        bad = "The refund of £420.00 from 15 October 2026 under INV-88412 has not arrived."
        errors, _ = check_pair(orig, bad)
        self.assertGreaterEqual(len(errors), 2)

    def test_06_catches_altered_quote(self) -> None:
        orig = 'They wrote verbatim "no further action will be taken" on 10 May 2026.'
        bad = "They wrote that nothing else would happen on 10 May 2026."
        errors, _ = check_pair(orig, bad)
        self.assertGreaterEqual(len(errors), 1)

    def test_07_flags_residual_ai_cliches(self) -> None:
        orig = (
            "I hope this email finds you well. It is important to note that we should delve into "
            "the issue seamlessly at your earliest convenience."
        )
        _, warnings = check_pair(orig, orig)
        self.assertGreaterEqual(len(warnings), 4)

    def test_08_catches_unrequested_translation(self) -> None:
        orig = "Salut! Nu mai pot ajunge mâine la ora 18:00 din cauza unei probleme."
        bad = "Hi! I cannot make tomorrow at 18:00 due to an issue."
        errors, _ = check_pair(orig, bad)
        self.assertGreaterEqual(len(errors), 1)
        errors_allowed, _ = check_pair(orig, bad, allow_translation=True)
        self.assertEqual(errors_allowed, [])

    def test_09_catches_unsolicited_apology(self) -> None:
        orig = "My refund of £420.50 (INV-88412) from 14 October 2026 still has not arrived."
        bad = "I am sorry to bother you, but my refund of £420.50 (INV-88412) from 14 October 2026 still has not arrived."
        errors, _ = check_pair(orig, bad)
        self.assertGreaterEqual(len(errors), 1)

    def test_10_preserves_percentages_and_durations(self) -> None:
        orig = "A 15% discount applies if you reply within 14 days."
        bad = "A 10% discount applies if you reply soon."
        errors, _ = check_pair(orig, bad)
        self.assertGreaterEqual(len(errors), 2)

    def test_11_preserves_proper_names(self) -> None:
        orig = "We submitted the report to Northern Transit Authority and adviser Ion Popescu confirmed receipt."
        bad = "We submitted the report to the authority and the adviser confirmed receipt."
        errors, _ = check_pair(orig, bad)
        self.assertGreaterEqual(len(errors), 2)

    def test_12_minimal_mode_guard(self) -> None:
        orig = "Please check the contract today and let me know if any files are missing."
        too_far = "Kindly review the entire documentation suite and provide comprehensive observations."
        light = "Please check the contract today and let me know if any documents are missing."
        e_bad, _ = check_pair(orig, too_far, mode="minimal")
        e_ok, _ = check_pair(orig, light, mode="minimal")
        self.assertGreaterEqual(len(e_bad), 1)
        self.assertEqual(e_ok, [])

    def test_13_language_detector(self) -> None:
        self.assertEqual(detect_lang("Bună ziua, mulțumesc pentru mesaj."), "ro")
        self.assertEqual(detect_lang("Hello, thank you for your message today."), "en")


if __name__ == "__main__":
    unittest.main()

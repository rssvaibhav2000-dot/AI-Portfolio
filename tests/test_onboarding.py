"""First open: profile creation onboarding before the homepage."""
import unittest

from ui import INDEX_HTML


class OnboardingTests(unittest.TestCase):
    def test_onboarding_before_homepage(self):
        # The gate sits before the header/nav homepage in the page, so a
        # first-time visitor meets profile creation, not TODAY as guest.
        self.assertLess(INDEX_HTML.index('id="onboarding"'),
                        INDEX_HTML.index("<header>"))
        for marker in (
                "Hi, I'm Aanvi.",
                "Before we start, make this space yours",
                "What should Aanvi call you?",
                'id="oUser"', 'id="oPass"', 'id="oLang"', 'id="oTone"',
                "Create my profile",
                "I already have a profile — log in",
                "Continue as guest",
                "Guest space is shared on this Aanvi",
                'role="dialog"', 'aria-modal="true"'):
            self.assertIn(marker, INDEX_HTML, marker)

    def test_gate_logic(self):
        for marker in (
                "function onboardGate(profile)",
                'onboardChoice() === "guest"',
                'setOnboardChoice("profile")',
                'setOnboardChoice("guest")',
                # returning users: no flash, straight to homepage
                'localStorage.getItem("aanvi-onboarding")',
                # demo previews are not gated
                'has("demo")',
                # logout brings the screen back, in login mode
                'setOnboardChoice(null); setOnboardMode("login")',
                # she knows name + tone from day one
                'api("/api/persona", {action:"set", name:display,',
                # client-side validation mirrors the server rules
                "{3,32}", "password.length < 8"):
            self.assertIn(marker, INDEX_HTML, marker)

    def test_no_personal_placeholders(self):
        self.assertNotIn('placeholder="vaibhav"', INDEX_HTML)
        self.assertNotIn('placeholder="Vaibhav"', INDEX_HTML)


if __name__ == "__main__":
    unittest.main()

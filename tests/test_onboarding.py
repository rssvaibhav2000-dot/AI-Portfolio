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
                "I already have a profile. Log in",
                "Continue as guest",
                "Guest space is shared.",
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

    def test_scene_not_stock_login(self):
        # The first screen is a scene: Aanvi with her modules orbiting,
        # the profile form beside her, promises in plain words.
        for marker in (
                'class="onboard-scene"', 'class="orbit-ring r1"',
                'class="orbit-chip oc-today"', 'class="orbit-chip oc-near"',
                'class="orbit-chip oc-fintrace"',
                "Fourteen ways to help",
                "Your space stays yours",
                "Talk or type anywhere",
                # dawn signature, not the stock blue/purple gradient
                "--accent:#ffb454", "--accent2:#ff7a93",
                "Palatino,Georgia,serif"):
            self.assertIn(marker, INDEX_HTML, marker)
        # high-contrast mode keeps its own palette
        self.assertIn("body:not(.high-contrast)", INDEX_HTML)

    def test_all_fourteen_modules_on_onboarding(self):
        # The line says fourteen, so all fourteen names are on the
        # first screen, and none are hidden on a phone.
        modules = ("TODAY", "AANVI", "BROWSER", "GLANCE", "NEAR",
                   "FINTRACE", "WORLDLENS", "BUYWISE", "OVERLAY",
                   "APPS", "LEARN", "STUDY", "GROW", "PROFILE")
        self.assertEqual(len(modules), 14)
        for name in modules:
            self.assertIn(
                'class="orbit-chip oc-%s"><i></i>%s'
                % (name.lower(), name), INDEX_HTML, name)
        self.assertEqual(INDEX_HTML.count('class="orbit-chip '), 14)
        # mobile: chips wrap in a readable cloud, never display:none
        self.assertIn(".orbit-chip{position:static;display:flex",
                      INDEX_HTML)
        self.assertNotIn(".oc-buywise,.oc-browser{display:none}",
                         INDEX_HTML)

    def test_no_personal_placeholders(self):
        self.assertNotIn('placeholder="vaibhav"', INDEX_HTML)
        self.assertNotIn('placeholder="Vaibhav"', INDEX_HTML)


if __name__ == "__main__":
    unittest.main()

# Django
from django.conf import settings
from django.test import SimpleTestCase


URL = "/"
# Scripts the AngularJS app needs, in load order.
SCRIPTS = ["/static/vendor/angular/angular.min.js",
           "/static/vendor/angular-route/angular-route.min.js",
           "/static/vendor/chart.js/dist/Chart.min.js",
           "/static/vendor/angular-chart.js/dist/angular-chart.min.js",
           "/static/app.js"]
# Required on every page (see CLAUDE.md, "Legal and display rules").
FOOTER = ["Data: ",
          "Lottizen (https://lottizen.com)",
          "CC BY 4.0",
          "Winning numbers originally published by OLG, BCLC, WCLC, Loto-Québec and Atlantic Lottery.",
          "Unofficial project. Not affiliated with or endorsed by OLG, BCLC or any lottery operator.",
          "Draws are independent. Past frequency does not predict future results."]


class IndexViewTests(SimpleTestCase):

    def setUp(self):

        self.response = self.client.get(URL)
        self.html = self.response.content.decode()


    def test_renders_index(self):

        self.assertEqual(self.response.status_code,
                         200)
        self.assertTemplateUsed(self.response,
                                "index.html")


    def test_scripts_in_order(self):

        positions = [self.html.find('src="' + src + '"') for src in SCRIPTS]
        self.assertNotIn(-1,
                         positions,
                         dict(zip(SCRIPTS,
                                  positions)))
        self.assertEqual(positions,
                         sorted(positions))


    def test_footer_notices(self):

        for text in FOOTER:
            with self.subTest(text=text):
                self.assertIn(text,
                              self.html)


    def test_no_template_tags_left(self):
        """Django rendered every {% %} tag."""

        self.assertNotIn("{%",
                         self.html)


    def test_no_angular_expressions_in_source(self):
        """index.html must not contain {{ }}: Django would render it, not AngularJS.

        Checks the source file, because Django silently renders {{item}} as "".
        """

        source = (settings.BASE_DIR / "frontend" / "index.html").read_text()
        self.assertNotIn("{{",
                         source)

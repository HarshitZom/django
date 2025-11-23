from django.test import SimpleTestCase
from django.utils.safestring import mark_safe

from ..utils import setup


class EscapeseqTests(SimpleTestCase):
    @setup({"escapeseq01": '{{ a|escapeseq|join:", " }}'})
    def test_escapeseq01(self):
        """
        escapeseq filter escapes each element in a sequence when used with
        autoescape on.
        """
        output = self.engine.render_to_string("escapeseq01", {"a": ["&", "<"]})
        self.assertEqual(output, "&amp;, &lt;")

    @setup(
        {
            "escapeseq02": (
                '{% autoescape off %}{{ a|escapeseq|join:", " }}{% endautoescape %}'
            )
        }
    )
    def test_escapeseq02(self):
        """
        escapeseq filter escapes each element in a sequence even when
        autoescape is off.
        """
        output = self.engine.render_to_string("escapeseq02", {"a": ["&", "<"]})
        self.assertEqual(output, "&amp;, &lt;")

    @setup(
        {
            "escapeseq03": (
                '{% autoescape off %}{{ a|join:", " }} -- {{ a|escapeseq|join:", " }}'
                "{% endautoescape %}"
            )
        }
    )
    def test_escapeseq03(self):
        """
        Compare escapeseq with unescaped join when autoescape is off.
        """
        output = self.engine.render_to_string("escapeseq03", {"a": ["&", "<"]})
        self.assertEqual(output, "&, < -- &amp;, &lt;")

    @setup({"escapeseq04": '{{ a|escapeseq|join:", " }}'})
    def test_escapeseq04(self):
        """
        escapeseq filter escapes HTML tags in each element.
        """
        output = self.engine.render_to_string(
            "escapeseq04", {"a": ["<b>Hello</b>", "<script>alert('XSS')</script>"]}
        )
        self.assertEqual(
            output,
            "&lt;b&gt;Hello&lt;/b&gt;, &lt;script&gt;alert(&#x27;XSS&#x27;)&lt;/script&gt;",
        )

    @setup(
        {
            "escapeseq05": (
                '{% autoescape off %}{{ a|escapeseq|join:", " }}{% endautoescape %}'
            )
        }
    )
    def test_escapeseq05(self):
        """
        escapeseq filter works with already safe strings, escaping them.
        """
        output = self.engine.render_to_string(
            "escapeseq05", {"a": [mark_safe("<b>safe</b>"), "<b>unsafe</b>"]}
        )
        # Both should be escaped since escapeseq always escapes
        self.assertEqual(output, "&lt;b&gt;safe&lt;/b&gt;, &lt;b&gt;unsafe&lt;/b&gt;")

    @setup({"escapeseq06": '{{ a|escapeseq|join:" & " }}'})
    def test_escapeseq06(self):
        """
        escapeseq filter works with join separator containing special characters.
        The join filter with autoescape on escapes the separator itself.
        """
        output = self.engine.render_to_string("escapeseq06", {"a": ["<", ">"]})
        self.assertEqual(output, "&lt; & &gt;")

    @setup(
        {
            "escapeseq07": (
                '{% autoescape off %}{{ a|escapeseq|join:", " }}{% endautoescape %}'
            )
        }
    )
    def test_escapeseq07(self):
        """
        escapeseq filter with various special characters.
        """
        output = self.engine.render_to_string(
            "escapeseq07", {"a": ["&", "<", ">", '"', "'"]}
        )
        self.assertEqual(output, "&amp;, &lt;, &gt;, &quot;, &#x27;")

    @setup({"escapeseq08": '{{ a|escapeseq|join:"" }}'})
    def test_escapeseq08(self):
        """
        escapeseq filter with empty join separator.
        """
        output = self.engine.render_to_string("escapeseq08", {"a": ["<", ">", "&"]})
        self.assertEqual(output, "&lt;&gt;&amp;")

    @setup({"escapeseq09": '{{ a|escapeseq|join:", " }}'})
    def test_escapeseq09(self):
        """
        escapeseq filter with mixed content types in sequence.
        """
        output = self.engine.render_to_string(
            "escapeseq09", {"a": ["text", 123, "<tag>", None]}
        )
        self.assertEqual(output, "text, 123, &lt;tag&gt;, None")

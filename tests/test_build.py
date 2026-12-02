import tempfile
import unittest
from pathlib import Path

from scripts.build import markdown


class MarkdownRenderingTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.project_dir = self.root / "project"
        self.output_dir = self.root / "output"
        (self.project_dir / "media").mkdir(parents=True)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_renders_project_images_and_linked_names(self):
        image = self.project_dir / "media" / "prototype.webp"
        image.write_bytes(b"image")

        result = markdown(
            "# Essais\n"
            "Première ligne\n"
            "suite du paragraphe.\n\n"
            "![Prototype](media/prototype.webp)\n\n"
            "[Profil](https://www.linkedin.com/in/example/) et **ROS 2**.",
            self.project_dir,
            self.output_dir,
        )

        self.assertIn("<h2>Essais</h2>", result)
        self.assertIn("<p>Première ligne suite du paragraphe.</p>", result)
        self.assertIn('src="media/prototype.webp" alt="Prototype"', result)
        self.assertIn('href="https://www.linkedin.com/in/example/"', result)
        self.assertIn('rel="noopener noreferrer"', result)
        self.assertIn("<strong>ROS 2</strong>", result)
        self.assertEqual(
            (self.output_dir / "media" / "prototype.webp").read_bytes(),
            b"image",
        )

    def test_escapes_raw_html(self):
        result = markdown(
            "<script>alert(1)</script>", self.project_dir, self.output_dir
        )

        self.assertIn("&lt;script&gt;", result)
        self.assertNotIn("<script>", result)

    def test_rejects_unsafe_link_schemes(self):
        with self.assertRaises(ValueError):
            markdown(
                "[profil](javascript:alert(1))",
                self.project_dir,
                self.output_dir,
            )

    def test_rejects_remote_images(self):
        with self.assertRaises(ValueError):
            markdown(
                "![Photo](https://example.com/photo.webp)",
                self.project_dir,
                self.output_dir,
            )


if __name__ == "__main__":
    unittest.main()

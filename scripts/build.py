from pathlib import Path
import html
import json
import re
import shutil
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
DIST = ROOT / "dist"
SITE_URL = "https://athar-m-siddique.github.io/website/"
PROJECT_CATEGORY_LABELS = {
    "stage": "Stage",
    "academic_industry": "Projet académique & industriel",
    "academic": "Projet académique",
    "personal": "Projet personnel",
}
PROJECT_CATEGORIES = {
    "ulb-ornithoptere-colibri": "stage",
    "isir-parkinson-vision": "stage",
    "polytech-detection-cancer-cutane": "academic_industry",
    "perso-audio-stm32": "personal",
    "perso-nn-gans-scratch": "personal",
}


def read(path):
    return path.read_text(encoding="utf-8")


INLINE_MARKDOWN = re.compile(
    r"!\[(?P<image_alt>[^\]]*)\]\((?P<image_url>[^\s)]+)(?:\s+\"(?P<image_title>[^\"]*)\")?\)"
    r"|\[(?P<link_label>[^\]]+)\]\((?P<link_url>[^\s)]+)(?:\s+\"(?P<link_title>[^\"]*)\")?\)"
    r"|`(?P<code>[^`]+)`"
    r"|\*\*(?P<strong>.+?)\*\*"
    r"|\*(?P<emphasis>[^*]+)\*"
)


def markdown_link(url):
    parsed = urlsplit(url)
    if parsed.scheme.lower() in {"http", "https"} and parsed.netloc:
        return url, True
    if parsed.scheme.lower() == "mailto" and parsed.path:
        return url, False
    if (
        parsed.scheme
        or url.startswith(("/", "\\", "//"))
        or "\\" in url
        or ".." in Path(unquote(parsed.path)).parts
    ):
        raise ValueError("Unsupported Markdown link URL: " + url)
    return url, False


def markdown_image(url, alt, folder, output_dir):
    parsed = urlsplit(url)
    image_path = Path(unquote(parsed.path))
    if (
        parsed.scheme
        or parsed.netloc
        or parsed.query
        or parsed.fragment
        or image_path.is_absolute()
        or ".." in image_path.parts
        or "\\" in url
    ):
        raise ValueError("Markdown images must use a local relative path: " + url)
    if image_path.suffix.lower() not in {".webp", ".jpg", ".jpeg", ".png"}:
        raise ValueError("Unsupported Markdown image format: " + url)
    if not alt.strip():
        raise ValueError("Markdown images require descriptive alt text: " + url)

    source = (folder / image_path).resolve()
    try:
        source.relative_to(folder.resolve())
    except ValueError as error:
        raise ValueError("Markdown image must be inside its project folder: " + url) from error
    if not source.is_file():
        raise FileNotFoundError("Markdown image not found: " + str(source))

    target = output_dir / image_path
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
    return image_path.as_posix()


def inline_markdown(text, folder, output_dir):
    parts = []
    position = 0
    for match in INLINE_MARKDOWN.finditer(text):
        parts.append(html.escape(text[position:match.start()]))
        if match.group("image_alt") is not None:
            src = markdown_image(
                match.group("image_url"),
                match.group("image_alt"),
                folder,
                output_dir,
            )
            title = match.group("image_title")
            title_attr = (
                ' title="' + html.escape(title, quote=True) + '"' if title else ""
            )
            parts.append(
                '<img src="' + html.escape(src, quote=True) +
                '" alt="' + html.escape(match.group("image_alt"), quote=True) +
                '"' + title_attr + ' loading="lazy" decoding="async">'
            )
        elif match.group("link_label") is not None:
            href, external = markdown_link(match.group("link_url"))
            title = match.group("link_title")
            title_attr = (
                ' title="' + html.escape(title, quote=True) + '"' if title else ""
            )
            external_attrs = (
                ' target="_blank" rel="noopener noreferrer"' if external else ""
            )
            parts.append(
                '<a href="' + html.escape(href, quote=True) + '"' +
                external_attrs + title_attr + '>' +
                html.escape(match.group("link_label")) + '</a>'
            )
        elif match.group("code") is not None:
            parts.append("<code>" + html.escape(match.group("code")) + "</code>")
        elif match.group("strong") is not None:
            parts.append("<strong>" + html.escape(match.group("strong")) + "</strong>")
        else:
            parts.append("<em>" + html.escape(match.group("emphasis")) + "</em>")
        position = match.end()

    parts.append(html.escape(text[position:]))
    return "".join(parts)


def markdown(text, folder, output_dir):
    parts = []
    paragraph = []
    list_tag = None

    def flush_paragraph():
        if paragraph:
            parts.append(
                "<p>" +
                inline_markdown(" ".join(paragraph), folder, output_dir) +
                "</p>"
            )
            paragraph.clear()

    def close_list():
        nonlocal list_tag
        if list_tag:
            parts.append("</" + list_tag + ">")
            list_tag = None

    for raw_line in text.strip().splitlines():
        line = raw_line.strip()
        line = line.strip()
        if not line:
            flush_paragraph()
            close_list()
            continue

        heading = re.match(r"^(#{1,6})\s+(.+?)\s*#*$", line)
        if heading:
            flush_paragraph()
            close_list()
            level = min(len(heading.group(1)) + 1, 6)
            parts.append(
                "<h" + str(level) + ">" +
                inline_markdown(heading.group(2), folder, output_dir) +
                "</h" + str(level) + ">"
            )
        else:
            list_item = re.match(r"^(?:[-*+]\s+|\d+\.\s+)(.+)$", line)
            if list_item:
                flush_paragraph()
                desired_tag = "ol" if re.match(r"^\d+\.\s+", line) else "ul"
                if list_tag != desired_tag:
                    close_list()
                    parts.append("<" + desired_tag + ">")
                    list_tag = desired_tag
                parts.append(
                    "<li>" +
                    inline_markdown(list_item.group(1), folder, output_dir) +
                    "</li>"
                )
            else:
                close_list()
                paragraph.append(line)

    flush_paragraph()
    close_list()
    return "\n".join(parts)


def render(template, values):
    result = template
    for key, value in values.items():
        result = result.replace("{{ " + key + " }}", str(value))
    return result


def prepare_project_images(project, folder):
    cover = project.get("coverImage")
    gallery = project.get("gallery", [])
    output_dir = DIST / "projects" / project["slug"]
    prepared = []

    for image in ([cover] if cover else []) + gallery:
        image_path = Path(image["file"])
        if image_path.is_absolute() or ".." in image_path.parts:
            raise ValueError("Invalid project image path: " + image["file"])
        if image_path.suffix.lower() not in {".webp", ".jpg", ".jpeg", ".png"}:
            raise ValueError("Unsupported project image format: " + image["file"])
        if not image.get("alt", "").strip():
            raise ValueError("Project images require descriptive alt text: " + image["file"])

        source = folder / image_path
        if not source.is_file():
            raise FileNotFoundError("Project image not found: " + str(source))
        target = output_dir / image_path
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        prepared.append({
            "file": image_path.as_posix(),
            "card_src": "projects/" + project["slug"] + "/" + image_path.as_posix(),
            "alt": image["alt"],
        })

    project["_cover"] = prepared[0] if cover else None
    project["_gallery"] = prepared[1:] if cover else prepared


def base_page(
    title, description, content, page_url, extra_scripts="", og_type="website", root="./"
):
    base = read(SRC / "layouts" / "base.html")
    json_ld = json.dumps({
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Person",
                "@id": SITE_URL + "#person",
                "name": "Athar Siddique",
                "description": "Étudiant ingénieur en robotique à Polytech Sorbonne.",
                "url": SITE_URL,
                "knowsAbout": [
                    "Robotique",
                    "ROS 2",
                    "Vision par ordinateur",
                    "Systèmes embarqués",
                    "Automatique et contrôle",
                    "Apprentissage automatique",
                ],
            },
            {
                "@type": "WebSite",
                "@id": SITE_URL + "#website",
                "name": "Athar Siddique — Robotique",
                "url": SITE_URL,
                "inLanguage": "fr-FR",
            },
            {
                "@type": "WebPage",
                "name": title,
                "description": description,
                "url": page_url,
                "inLanguage": "fr-FR",
                "isPartOf": {"@id": SITE_URL + "#website"},
                "about": {"@id": SITE_URL + "#person"},
            },
        ],
    }, ensure_ascii=False)
    return render(base, {
        "title": title,
        "description": description,
        "og_type": og_type,
        "url": page_url,
        "root": root,
        "extra_scripts": extra_scripts,
        "json_ld": json_ld,
        "content": content,
    })


def project_card(project):
    domains = project["domain"]
    stack = "".join("<span>" + html.escape(item) + "</span>" for item in project["stack"])
    cover = ""
    if project["_cover"]:
        cover = (
            '<img class="project-card-image" src="' +
            html.escape(project["_cover"]["card_src"], quote=True) +
            '" alt="' + html.escape(project["_cover"]["alt"], quote=True) +
            '" loading="lazy" decoding="async">'
        )
    return (
        '<article class="card project-card" data-category="' + html.escape(project["category"]) +
        '" data-domains="' + html.escape(domains) + '">'
        + cover +
        '<p class="project-type">' + html.escape(project["categoryLabel"]) + '</p>'
        '<p class="eyebrow">' + html.escape(project["domainLabel"]) + '</p>'
        '<h2>' + html.escape(project["title"]) + '</h2>'
        '<p>' + html.escape(project["summary"]) + '</p>'
        '<div class="badges">' + stack + '</div>'
        '<a href="projects/' + html.escape(project["slug"]) + '/index.html">Voir le projet →</a>'
        '</article>'
    )


def main():
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir(parents=True)

    projects = []
    project_dir = SRC / "projects"
    for folder in sorted(project_dir.iterdir()):
        metadata_file = folder / "project.json"
        if not metadata_file.exists():
            continue
        project = json.loads(read(metadata_file))
        project.setdefault(
            "category", PROJECT_CATEGORIES.get(project["slug"], "academic")
        )
        project["categoryLabel"] = PROJECT_CATEGORY_LABELS[project["category"]]
        project["_folder"] = folder
        prepare_project_images(project, folder)
        projects.append(project)

    cards = "\n".join(project_card(project) for project in projects)
    featured = "\n".join(
        project_card(project) for project in projects if project.get("featured")
    )

    page_values = {
        "root": "./",
        "featured_projects": featured,
        "project_cards": cards,
    }
    page_urls = {
        "index.html": SITE_URL,
        "projects.html": SITE_URL + "projects.html",
        "about.html": SITE_URL + "about.html",
    }
    for filename in ("index.html", "projects.html", "about.html"):
        source = read(SRC / "pages" / filename)
        content = render(source, page_values)
        description = {
            "index.html": "Athar Siddique, étudiant ingénieur en robotique à Polytech Sorbonne : projets en ROS 2, vision par ordinateur, systèmes embarqués et contrôle.",
            "projects.html": "Découvrez les projets d'Athar Siddique en robotique, ROS 2, vision par ordinateur, intelligence artificielle et systèmes embarqués.",
            "about.html": "Formation, compétences et expériences d'Athar Siddique, étudiant ingénieur en robotique à Polytech Sorbonne.",
        }[filename]
        title = {
            "index.html": "Athar Siddique | Étudiant ingénieur en robotique",
            "projects.html": "Projets en robotique et IA | Athar Siddique",
            "about.html": "Profil et compétences | Athar Siddique",
        }[filename]
        extra = '<script src="./assets/js/filter.js" defer></script>' if filename == "projects.html" else ""
        (DIST / filename).write_text(
            base_page(title, description, content, page_urls[filename], extra),
            encoding="utf-8",
        )

    project_layout = read(SRC / "layouts" / "project.html")
    for project in projects:
        folder = project["_folder"]
        output_dir = DIST / "projects" / project["slug"]
        output_dir.mkdir(parents=True, exist_ok=True)
        description = markdown(
            read(folder / project["description"]), folder, output_dir
        )
        badges = "".join(
            "<span>" + html.escape(item) + "</span>" for item in project["stack"]
        )
        metrics = "".join(
            '<article class="card metric"><strong>' +
            html.escape(str(metric["value"])) + "</strong>" +
            html.escape(metric["label"]) + "</article>"
            for metric in project.get("metrics", [])
        )
        if metrics:
            metrics = '<section class="metrics">' + metrics + "</section>"

        cover_image = ""
        if project["_cover"]:
            cover_image = (
                '<img class="project-cover" src="' +
                html.escape(project["_cover"]["file"], quote=True) +
                '" alt="' + html.escape(project["_cover"]["alt"], quote=True) +
                '" loading="lazy" decoding="async">'
            )
        gallery = ""
        if project["_gallery"]:
            gallery_images = "".join(
                '<img src="' + html.escape(image["file"], quote=True) +
                '" alt="' + html.escape(image["alt"], quote=True) +
                '" loading="lazy" decoding="async">'
                for image in project["_gallery"]
            )
            gallery = (
                '<section class="project-gallery" aria-label="Galerie du projet">'
                '<h2>Galerie</h2><div class="project-gallery-grid">' +
                gallery_images + "</div></section>"
            )
        content = render(project_layout, {
            "category_label": project["categoryLabel"],
            "cover_image": cover_image,
            "gallery": gallery,
            "domain_label": project["domainLabel"],
            "period": project["period"],
            "title": project["title"],
            "summary": project["summary"],
            "description": description,
            "stack_badges": badges,
            "metrics": metrics,
        })
        page = base_page(
            project["title"] + " — Athar Siddique",
            project["summary"],
            content,
            SITE_URL + "projects/" + project["slug"] + "/",
            og_type="article",
            root="../../",
        )
        (output_dir / "index.html").write_text(page, encoding="utf-8")

    shutil.copytree(SRC / "assets", DIST / "assets")

    urls = [SITE_URL, SITE_URL + "projects.html", SITE_URL + "about.html"]
    urls += [SITE_URL + "projects/" + project["slug"] + "/" for project in projects]
    sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    sitemap += "".join("  <url><loc>" + html.escape(url) + "</loc></url>\n" for url in urls)
    sitemap += "</urlset>\n"
    (DIST / "sitemap.xml").write_text(sitemap, encoding="utf-8")
    (DIST / "robots.txt").write_text("User-agent: *\nAllow: /\n\nSitemap: " + SITE_URL + "sitemap.xml\n", encoding="utf-8")

    print("Build termine : " + str(len(projects)) + " projets dans dist/")


if __name__ == "__main__":
    main()

from pathlib import Path
import html
import json
import shutil


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
DIST = ROOT / "dist"
SITE_URL = "https://athar-m-siddique.github.io/website/"


def read(path):
    return path.read_text(encoding="utf-8")


def markdown(text):
    parts = []
    for line in text.strip().splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("# "):
            parts.append("<h1>" + html.escape(line[2:].strip()) + "</h1>")
        elif line.startswith("## "):
            parts.append("<h2>" + html.escape(line[3:].strip()) + "</h2>")
        elif line.startswith("#"):
            parts.append("<h2>" + html.escape(line.lstrip("#").strip()) + "</h2>")
        else:
            parts.append("<p>" + html.escape(line) + "</p>")
    return "\n".join(parts)


def render(template, values):
    result = template
    for key, value in values.items():
        result = result.replace("{{ " + key + " }}", str(value))
    return result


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
    return (
        '<article class="card project-card" data-domains="' + html.escape(domains) + '">'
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
        project["_folder"] = folder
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
        description = markdown(read(folder / project["description"]))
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

        content = render(project_layout, {
            "domain_label": project["domainLabel"],
            "period": project["period"],
            "title": project["title"],
            "summary": project["summary"],
            "description": description,
            "stack_badges": badges,
            "metrics": metrics,
        })
        output_dir = DIST / "projects" / project["slug"]
        output_dir.mkdir(parents=True)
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

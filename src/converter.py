"""Convert Zendesk articles from HTML to Markdown files."""

from pathlib import Path

from bs4 import BeautifulSoup
from markdownify import markdownify

HEADINGS = ["h1", "h2", "h3", "h4", "h5", "h6"]


def convert_article(article: dict) -> str:
    url_line = f"Article URL: {article['html_url']}"
    soup = BeautifulSoup(article["body"], "html.parser")

    replace_iframe_video(soup)
    convert_callouts(soup)
    clean_headings(soup, url_line)

    # Markdownify drops images in headings and tables unless their direct parent is listed.
    image_parents = {image.parent.name for image in soup.find_all("img")}
    body = markdownify(
        str(soup),
        heading_style="ATX",
        escape_underscores=False,
        table_infer_header=True,
        keep_inline_images_in=image_parents,
    )
    return remove_space(f"# {article['title'].strip()}\n\n{url_line}\n\n{body}")


def replace_iframe_video(soup: BeautifulSoup) -> None:
    for embed in soup.find_all(["iframe", "video"]):
        # A video can keep its address in a <source> tag inside it.
        source = embed if embed.get("src") else embed.find("source", src=True)
        if source is None:
            continue
        address = source["src"]
        if address.startswith("//"):
            address = "https:" + address
        link = soup.new_tag("a", href=address)
        link.string = embed.get("title") or "Embedded content"
        embed.replace_with(link)


def convert_callouts(soup: BeautifulSoup) -> None:
    for table in soup.find_all("table"):
        rows = table.find_all("tr")
        if all(len(row.find_all(["td", "th"])) == 1 for row in rows):
            table.name = "blockquote"
            for tag in table.find_all(["tr", "td", "th"]):
                tag.name = "div"
            for heading in table.find_all(HEADINGS):
                heading.name = "p"


def clean_headings(soup: BeautifulSoup, url_line: str) -> None:
    for heading in soup.find_all(HEADINGS):
        if heading.get_text(strip=True):
            url_paragraph = soup.new_tag("p")
            url_paragraph.string = url_line
            heading.insert_after(url_paragraph)
        else:
            heading.name = "p"


def remove_space(markdown: str) -> str:
    lines = []
    in_code = False
    for line in markdown.replace("\xa0", " ").split("\n"):
        line = line.rstrip()
        if line.lstrip().startswith("```"):
            in_code = not in_code
        if line == "" and lines and lines[-1] == "" and not in_code:
            continue
        lines.append(line)
    return "\n".join(lines).strip() + "\n"


def save_articles(articles: list[dict], folder: Path) -> int:
    markdown_by_id = {}
    for article in articles:
        markdown_by_id[article["id"]] = convert_article(article)

    folder.mkdir(parents=True, exist_ok=True)
    for old_file in folder.glob("*.md"):
        old_file.unlink()
    for article_id, markdown in markdown_by_id.items():
        path = folder / f"{article_id}.md"
        path.write_text(markdown, encoding="utf-8", newline="\n")
    return len(markdown_by_id)

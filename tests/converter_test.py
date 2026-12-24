import pytest

from src.converter import convert_article, save_articles

URL = "https://support.optisigns.com/hc/en-us/articles/1-Test"
URL_LINE = f"Article URL: {URL}"


def make_article(body, article_id=1):
    return {"id": article_id, "title": "Test", "html_url": URL, "body": body}


def test_article_without_headings_has_title_and_url():
    markdown = convert_article(make_article("<p>Open my_file</p>"))
    assert markdown == f"# Test\n\n{URL_LINE}\n\nOpen my_file\n"


def test_every_section_has_the_url():
    markdown = convert_article(make_article("<h2>One</h2><p>A</p><h3>Two</h3><p>B</p>"))
    assert f"## One\n\n{URL_LINE}\n\nA" in markdown
    assert f"### Two\n\n{URL_LINE}\n\nB" in markdown


def test_heading_without_text_is_not_a_section():
    markdown = convert_article(make_article('<h2>&nbsp;</h2><h2><b><img src="a.png"></b></h2>'))
    assert "##" not in markdown
    assert "![](a.png)" in markdown


def test_relative_links_stay_relative():
    body = '<a href="/hc/en-us/articles/2">Next</a> <a href="#Setup">Setup</a>'
    markdown = convert_article(make_article(body))
    assert "[Next](/hc/en-us/articles/2) [Setup](#Setup)" in markdown


def test_code_block_is_kept():
    body = "<pre># not a heading<br><br><br>my_var&nbsp;= 1</pre>"
    markdown = convert_article(make_article(body))
    assert "```\n# not a heading\n\n\nmy_var = 1\n```" in markdown
    assert markdown.count(URL_LINE) == 1


def test_iframe_becomes_a_link():
    body = '<iframe src="//www.youtube.com/embed/abc"></iframe>'
    markdown = convert_article(make_article(body))
    assert "[Embedded content](https://www.youtube.com/embed/abc)" in markdown


def test_scripts_and_styles_are_removed():
    body = "<style>p {}</style><script>alert(1)</script><p>Hello</p>"
    assert convert_article(make_article(body)) == convert_article(make_article("<p>Hello</p>"))


def test_callout_becomes_a_blockquote():
    body = "<table><tr><td><h4>NOTE</h4></td></tr><tr><td>Be careful</td></tr></table>"
    markdown = convert_article(make_article(body))
    assert "> NOTE\n>\n> Be careful" in markdown


def test_table_keeps_columns_and_images():
    body = (
        "<table><tr><td>Name</td><td>Photo</td></tr>"
        '<tr><td>TV</td><td><p><img src="tv.png"></p></td></tr></table>'
    )
    markdown = convert_article(make_article(body))
    assert "| Name | Photo |\n| --- | --- |\n| TV | ![](tv.png) |" in markdown


def test_save_replaces_old_files_with_identical_output(tmp_path):
    (tmp_path / "99.md").write_text("old")
    articles = [make_article("<p>One</p><p>Two</p>", 1), make_article("<p>Three</p>", 2)]

    assert save_articles(articles, tmp_path) == 2
    first_run = {file.name: file.read_bytes() for file in tmp_path.iterdir()}
    save_articles(articles, tmp_path)
    second_run = {file.name: file.read_bytes() for file in tmp_path.iterdir()}

    assert sorted(first_run) == ["1.md", "2.md"]
    assert first_run == second_run
    assert b"\r" not in first_run["1.md"]


def test_failed_conversion_keeps_old_files(tmp_path):
    (tmp_path / "99.md").write_text("old")
    with pytest.raises(KeyError):
        save_articles([{"id": 1}], tmp_path)
    assert (tmp_path / "99.md").exists()

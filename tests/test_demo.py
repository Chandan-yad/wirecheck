"""`wirecheck demo` shows every family on its built-in project, and nothing spurious."""

from wirecheck import cli, demo


def test_demo_finds_the_planted_defects():
    text, result = demo.run()
    errors = sorted({f.rule for f in result.findings if f.severity.value == "error"})
    assert errors == ["WC101", "WC105", "WC201", "WC303", "WC401", "WC404"]
    assert "get_by_email(email)" in text
    assert "Did you mean `main`" not in text  # a far-off name is no suggestion


def test_demo_keep_builds_a_project_you_can_recheck(tmp_path, capsys):
    target = tmp_path / "demo"
    assert cli.main(["demo", "--keep", str(target), "--no-color"]) == 0
    assert (target / "shop" / "service.py").is_file()
    assert "wirecheck check" in capsys.readouterr().out


def test_demo_keep_refuses_a_non_empty_directory(tmp_path, capsys):
    (tmp_path / "x").write_text("x")
    assert cli.main(["demo", "--keep", str(tmp_path)]) == 2

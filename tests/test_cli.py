import json
import pytest
from movie_finder.__main__ import main


@pytest.mark.parametrize("args", [
    ["search", "Toy Story"], ["rank", "--genre", "Drama", "--k", "3"],
    ["detail", "1"], ["compare", "1", "260"], ["summary"],
])
def test_cli_emits_json(args, capsys):
    main(args)
    result = json.loads(capsys.readouterr().out)
    assert result
    if args[0] == "compare":
        assert [m["movie_id"] for m in result] == [1, 260]


def test_cli_bad_id_has_helpful_error(capsys):
    with pytest.raises(SystemExit) as error:
        main(["detail", "99999999"])
    assert error.value.code == 2
    assert "error:" in capsys.readouterr().err

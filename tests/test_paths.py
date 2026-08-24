from tfm_pe.paths import DATA_ROOT, REPOSITORY_ROOT, WANGHEYI_WORKSPACE


def test_collaboration_layout_paths() -> None:
    assert DATA_ROOT == REPOSITORY_ROOT / "data"
    assert WANGHEYI_WORKSPACE == REPOSITORY_ROOT / "workspace" / "wangheyi"
    assert (DATA_ROOT / "metadata.md").is_file()
    assert (WANGHEYI_WORKSPACE / "configs" / "splits.yaml").is_file()

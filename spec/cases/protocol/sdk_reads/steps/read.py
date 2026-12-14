import via
import viasdk


def generate(step):
    assert "surface.terrain_at" in step.methods
    assert not step.supports("surface.terrain_at")
    step.out.instance("part", "block_0600", at=(-1250, 1000, 2.375), face=37.5)


def lint(step):
    assert via.Step is viasdk.Step and via.RpcError is viasdk.RpcError
    assert step.features().names == step.features("*").names
    rows = step.features(["b", "a", "a"], columns=["label"])
    assert rows.names == ["a", "b"]
    assert rows.attrs(0)["label"] == 12
    assert rows.points(0).tolist() == [[-1250, 1000]]
    assert not step.supports("unknown.method")
    try:
        step.features(["a", "missing"])
    except (LookupError, via.RpcError) as error:
        assert "missing" in str(error)
    else:
        raise AssertionError("expected the missing name to fail")
    if step.id == "worker":
        assert step.supports("surface.terrain_at")
        assert step.ground([-1250], [1000]) == [0.125]
        try:
            step.call("unknown.method")
        except via.RpcError as error:
            assert error.code == -32601
        else:
            raise AssertionError("expected method not found")
    else:
        assert not step.methods
        try:
            step.features(resolve_names=["start"])
        except via.NotAWorker:
            pass
        else:
            raise AssertionError("expected a worker requirement")
    parts = step.instances()
    step.info("read", "step." + step.id, "read the placement", "nothing to do",
              data={"x_mm": int(parts["x"][0]), "z_m": float(parts["z"][0]),
                    "face_mdeg": int(parts["face"][0]), "text": rows.attrs(0, raw=True)["label"]},
              explain="The same placement and text in both transports.")

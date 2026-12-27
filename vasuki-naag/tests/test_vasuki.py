import numpy as np
import pytest

from vasuki import geometry as G
from vasuki.scene import Reel, Timeline


@pytest.fixture(scope="module")
def model():
    v, d = G.build(H=4.0)
    return v, d


@pytest.fixture(scope="module")
def reel():
    return Reel(W=216, H=384, spacing=6.0, verbose=False)


def test_seven_crowned_heads(model):
    v, d = model
    assert len(v.heads) == 7
    for gid in range(1, 8):
        for part in ("neck", "head", "eye", "tongue", "crown", "collar"):
            assert f"{part}{gid}" in v.cloud.names
    assert "body" in v.cloud.names


def test_normals_are_unit_and_model_sits_on_the_floor(model):
    _, d = model
    n = np.linalg.norm(d["N"], axis=1)
    assert np.allclose(n, 1, atol=1e-3)
    assert d["P1"][:, 1].min() > -2.0
    assert np.isfinite(d["P1"]).all() and np.isfinite(d["P0"]).all()


def test_crowns_are_gold_metal_and_eyes_glow(model):
    v, d = model
    crown = d["part"] == v.cloud.names.index("crown1")
    assert (d["mat"][crown, 2] == 1).mean() > 0.6
    eye = d["part"] == v.cloud.names.index("eye1")
    assert d["mat"][eye, 3].max() > 0.5


def test_hood_flares_only_on_necks(model):
    v, d = model
    body = d["part"] == v.cloud.names.index("body")
    assert np.allclose(d["P0"][body], d["P1"][body])
    neck = d["part"] == v.cloud.names.index("neck1")
    spread = np.linalg.norm(d["P1"][neck] - d["P0"][neck], axis=1)
    assert spread.max() > 50


def test_even_ring_sampling_on_a_flat_hood():
    a, b = np.array([200.0]), np.array([14.0])
    nth = np.array([400])

    def speed(ri, t):
        return np.hypot(a[ri] * np.sin(t), b[ri] * np.cos(t))

    _, th = G.even_angles(speed, None, nth, np.zeros(1))
    p = np.stack([a[0] * np.cos(th), b[0] * np.sin(th)], 1)
    d = np.linalg.norm(np.diff(np.vstack([p, p[:1]]), axis=0), axis=1)
    assert d.std() / d.mean() < 0.08


def test_formation_order(model):
    v, d = model
    tb = lambda name: d["tb"][d["part"] == v.cloud.names.index(name)].mean()
    assert tb("body") < tb("neck1") < tb("head1") < tb("crown1")
    assert d["tb"].max() < Timeline.WAKE


def _kinds(reel, t):
    import vasuki.kernel as K
    d = reel.d
    cam = reel.camera(t)
    G_ = reel.groups(t)
    p = reel.params(t, cam, reel.W, reel.Hpx)
    args = [K.ptr(d[k]) for k in ("P1", "P0", "N", "alb", "mat", "rad", "tb", "fl", "grp", "w", "tt", "ao", "sh")]
    reel.lib.animate(p, *args, K.ptr(G_), K.ptr(reel.pt))
    return reel.pt[:, 7].copy()


def test_dust_gathers_into_the_serpent(reel):
    k0 = _kinds(reel, 0.5)
    k1 = _kinds(reel, 8.0)
    k2 = _kinds(reel, 20.0)
    assert (k0 == 1).sum() == 0 and (k0 == 2).sum() > 0
    assert 0 < (k1 == 1).sum() < (k2 == 1).sum()
    assert (k2 == 2).sum() == 0


def test_tongues_hidden_between_flicks(reel):
    d = reel.d
    tongue = d["tt"] >= 0
    gid = 1
    t_mid = reel.flicks[gid][0] + 0.3
    t_off = Timeline.WAKE + 0.5
    k_on = _kinds(reel, t_mid)
    k_off = _kinds(reel, t_off)
    sel = tongue & (d["grp"] == gid)
    assert (k_off[sel] != 0).sum() == 0
    assert (k_on[sel] != 0).sum() > 0


def test_frames_render_and_are_deterministic(reel):
    a = reel.frame(20.0)
    b = reel.frame(20.0)
    assert a.shape == (384, 216, 3) and a.dtype == np.uint8
    assert np.array_equal(a, b)
    assert a.mean() > 25
    dark = reel.frame(0.0)
    assert dark.mean() < 5          # fades in from black


def test_score_length_and_level():
    from vasuki.audio import score
    import tempfile, os
    with tempfile.TemporaryDirectory() as td:
        out = score(os.path.join(td, "a.wav"))
    assert out.shape[1] == 2
    assert np.abs(out).max() <= 0.9

import os
from flask import Blueprint, render_template, current_app, url_for
from .state import STATE
from config import CONFIG

views_bp = Blueprint("views", __name__)


@views_bp.route("/")
def index():
    """
    Halaman utama dashboard: list semua kamera + status ringkas + live stream.
    """
    data = STATE.get_all()
    cameras = []

    for cam_conf in CONFIG.cameras:
        cam_state = data.get(cam_conf.id)
        if cam_state is None:
            cameras.append({
                "id": cam_conf.id,
                "name": cam_conf.name,
                "stream_url": cam_conf.stream_url,
                "status": "BELUM ADA DATA",
                "density_percentage": None,
                "total_vehicles": None,
            })
        else:
            cameras.append({
                "id": cam_conf.id,
                "name": cam_conf.name,
                "stream_url": cam_conf.stream_url,
                "status": cam_state.get("status", "UNKNOWN"),
                "density_percentage": cam_state.get("density_percentage"),
                "total_vehicles": cam_state.get("total_vehicles"),
            })

    return render_template("dashboard.html", cameras=cameras)


@views_bp.route("/cameras/<camera_id>")
def camera_detail(camera_id):
    """
    Halaman detail satu kamera: tampilkan info lengkap + snapshot.
    """
    cam_state = STATE.get(camera_id)
    cam_conf = next((c for c in CONFIG.cameras if c.id == camera_id), None)

    if cam_conf is None:
        return render_template(
            "camera_detail.html",
            error="Kamera tidak ditemukan",
            camera=None,
            state=None,
            snapshot_url=None,
        )

    # Cek apakah snapshot file ada
    snapshot_rel = f"snapshots/{cam_conf.id}.jpg"
    snapshot_path = os.path.join(current_app.static_folder, snapshot_rel)
    if os.path.exists(snapshot_path):
        snapshot_url = url_for("static", filename=snapshot_rel)
    else:
        snapshot_url = None

    if cam_state is None:
        return render_template(
            "camera_detail.html",
            error="Belum ada data untuk kamera ini",
            camera=cam_conf,
            state=None,
            snapshot_url=snapshot_url,
        )

    return render_template(
        "camera_detail.html",
        error=None,
        camera=cam_conf,
        state=cam_state,
        snapshot_url=snapshot_url,
    )

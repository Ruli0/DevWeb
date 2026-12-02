#!/usr/bin/env python3
"""Landmarks FaceMesh (478 pts) sur les portraits. Usage: /tmp/venv-lm312/bin/python landmarks.py [perso ...]"""
import sys, json, os, cv2, numpy as np
import mediapipe as mp
from mediapipe.python.solutions import face_mesh_connections as C
HERE = os.path.dirname(os.path.abspath(__file__))
IMG = "/home/user/DevWeb/terrarium-labo/videos/dialogues/images/%s/base.png"
W, H = 1080, 1920
def obj_tris():
    t = []
    for l in open(os.path.join(HERE, "canonical_face_model.obj")):
        if l.startswith("f "):
            t.append([int(p.split("/")[0]) - 1 for p in l.split()[1:4]])
    return t
def idx(conns):
    return sorted({i for c in conns for i in c})
def detect(img, crop=None):
    """crop=(x0,y0,x1,y1) zoomé x4 si précisé; renvoie pts pixels dans l'image complète."""
    x0, y0, x1, y1 = crop or (0, 0, W, H)
    sub = img[y0:y1, x0:x1]
    s = 4 if crop else 1
    if s != 1: sub = cv2.resize(sub, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
    with mp.solutions.face_mesh.FaceMesh(static_image_mode=True, max_num_faces=1,
            refine_landmarks=True, min_detection_confidence=0.2) as fm:
        r = fm.process(cv2.cvtColor(sub, cv2.COLOR_BGR2RGB))
    if not r.multi_face_landmarks: return None
    h, w = sub.shape[:2]
    return np.array([[x0 + p.x * w / s, y0 + p.y * h / s, p.z * w / s] for p in r.multi_face_landmarks[0].landmark])
def main(names):
    tris = obj_tris()
    for n in names:
        img = cv2.imread(IMG % n)
        mode = "full"
        pts = detect(img)
        if pts is None:
            pts = detect(img, (240, 200, 840, 1300)); mode = "crop"
        if pts is None: print(n, "ECHEC"); continue
        groups = {
            "lips": idx(C.FACEMESH_LIPS), "left_eye": idx(C.FACEMESH_LEFT_EYE), "right_eye": idx(C.FACEMESH_RIGHT_EYE),
            "left_eyebrow": idx(C.FACEMESH_LEFT_EYEBROW), "right_eyebrow": idx(C.FACEMESH_RIGHT_EYEBROW),
            "left_iris": idx(C.FACEMESH_LEFT_IRIS), "right_iris": idx(C.FACEMESH_RIGHT_IRIS),
            "face_oval": idx(C.FACEMESH_FACE_OVAL)}
        # "left"/"right" = convention MediaPipe (côté du sujet)
        bb = [float(pts[:468, 0].min()), float(pts[:468, 1].min()), float(pts[:468, 0].max()), float(pts[:468, 1].max())]
        json.dump({"image": IMG % n, "size": [W, H], "mode": mode, "n_points": len(pts),
                   "points": [[round(float(a), 2) for a in p] for p in pts],
                   "indices": groups, "triangles": tris, "bbox": bb,
                   "note": "points[i]=[x_px,y_px,z_px relatif (neg=vers camera)]; 468-477 = iris (472 gauche? voir left_iris/right_iris)"},
                  open(os.path.join(HERE, n + ".json"), "w"))
        ov = img.copy()
        for t in tris:
            cv2.polylines(ov, [pts[t, :2].astype(np.int32)], True, (0, 255, 255), 1, cv2.LINE_AA)
        cols = {"lips": (0, 0, 255), "left_eye": (0, 255, 0), "right_eye": (0, 255, 0), "left_eyebrow": (255, 0, 0),
                "right_eyebrow": (255, 0, 0), "left_iris": (255, 0, 255), "right_iris": (255, 0, 255), "face_oval": (0, 165, 255)}
        for g, ii in groups.items():
            for i in ii: cv2.circle(ov, tuple(pts[i, :2].astype(int)), 3, cols[g], -1)
        x0, y0, x1, y1 = [int(v) for v in (bb[0] - 80, bb[1] - 120, bb[2] + 80, bb[3] + 80)]
        crop = ov[max(y0, 0):y1, max(x0, 0):x1]
        cv2.imwrite(os.path.join(HERE, "overlay_%s.png" % n), crop)
        print(n, mode, "bbox", [round(v) for v in bb])
if __name__ == "__main__":
    main(sys.argv[1:] or ["michael", "onyx", "lewis"])

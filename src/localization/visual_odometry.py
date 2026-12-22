"""Experimental two-view monocular geometry. No metric pose, no SLAM claim."""
import argparse
import json
from pathlib import Path


def estimate(first, second, calibration):
    import cv2
    import numpy as np
    cfg = json.loads(Path(calibration).read_text(encoding="utf8"))
    K = np.asarray(cfg["camera_matrix"], dtype=float)
    d = np.asarray(cfg["distortion_coefficients"], dtype=float)
    size = (int(cfg["image_width"]), int(cfg["image_height"]))
    if K.shape != (3, 3) or not np.isfinite(K).all() or not np.isfinite(d).all() or min(K[0,0], K[1,1]) <= 0:
        raise ValueError("Invalid intrinsics")
    orb = cv2.ORB_create(nfeatures=1800)
    def features(path):
        img = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
        if img is None or (img.shape[1], img.shape[0]) != size:
            raise ValueError("Image missing or not at calibrated resolution")
        return orb.detectAndCompute(img, None)
    k1, f1 = features(first)
    k2, f2 = features(second)
    def reject(reason, matches=0):
        return {"status": "UNVERIFIED", "reason": reason, "matches": matches}
    if f1 is None or f2 is None or min(len(f1),len(f2)) < 30:
        return reject("insufficient features")
    matcher = cv2.BFMatcher(cv2.NORM_HAMMING)
    def good(a,b):
        return {p[0].queryIdx:p[0].trainIdx for p in matcher.knnMatch(a,b,k=2)
                if len(p)==2 and p[0].distance < 0.75*p[1].distance}
    ab, ba = good(f1,f2), good(f2,f1)
    pairs = [(i,j) for i,j in ab.items() if ba.get(j)==i]
    if len(pairs) < 30:
        return reject("insufficient mutual matches",len(pairs))
    a = np.float64([k1[i].pt for i,j in pairs])
    b = np.float64([k2[j].pt for i,j in pairs])
    if float(np.median(np.linalg.norm(a-b,axis=1))) < 2:
        return reject("insufficient apparent motion",len(pairs))
    a = cv2.undistortPoints(a[:,None,:], K,d,P=K).reshape(-1,2)
    b = cv2.undistortPoints(b[:,None,:], K,d,P=K).reshape(-1,2)
    E, mask = cv2.findEssentialMat(a,b,K,method=cv2.RANSAC,prob=.999,threshold=1.5)
    H, hmask = cv2.findHomography(a,b,cv2.RANSAC,3.0)
    if E is None or mask is None or E.shape != (3,3):
        return reject("essential matrix ambiguous",len(pairs))
    if hmask is not None and int(hmask.sum()) >= 0.85 * int(mask.sum()):
        return reject("planar scene or rotation ambiguity",len(pairs))
    count,R,t,_ = cv2.recoverPose(E,a,b,K,mask=mask)
    if count < 25 or count/len(pairs) < .4 or not np.isfinite(R).all() or not np.isfinite(t).all():
        return reject("weak cheirality or geometry",len(pairs))
    return {"status":"CANDIDATE_ONLY","matches":len(pairs),"inliers":int(count),
            "rotation_camera_frame":R.tolist(),"translation_direction_camera_frame":t.ravel().tolist(),
            "metric_scale":None,"verified_pose":False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("first")
    p.add_argument("second")
    p.add_argument("--calibration",required=True)
    a=p.parse_args()
    print(json.dumps(estimate(a.first,a.second,a.calibration),indent=2))


if __name__=="__main__":
    main()

"""Local camera experiment seeded by the user's selected cap in Trophy P1.

Track the selected patch in both directions from the reference. Keep the
reference immutable so an occluder cannot become the new template.
"""
import argparse
from pathlib import Path

import cv2
import numpy as np


def follow(frames, seed, box, direction, centers):
    x, y, w, h = box
    template = frames[seed][y:y+h, x:x+w].copy()
    position = np.array([x, y], dtype=float)
    velocity = np.zeros(2)
    camera = position.copy()
    for i in range(seed, len(frames) if direction == 1 else -1, direction):
        predicted = position + velocity
        left, top = np.maximum(0, predicted.astype(int) - 55)
        region = frames[i][top:int(predicted[1])+h+55, left:int(predicted[0])+w+55]
        scores = cv2.matchTemplate(region, template, cv2.TM_CCOEFF_NORMED)
        _, score, _, (dx, dy) = cv2.minMaxLoc(scores)
        scores[max(0,dy-h//2):dy+h//2+1,max(0,dx-w//2):dx+w//2+1] = -1
        if score >= .68 and score - scores.max() >= .055:
            observed = np.array([left+dx, top+dy], dtype=float)
            velocity = .65*velocity + .35*np.clip(observed-position,-8,8)
            position = observed
        else:
            velocity *= .75
            position += velocity
        camera += .25*(position-camera)
        centers[i] = int(camera[0]+w/2), int(camera[1]+h/2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    cap = cv2.VideoCapture(args.source)
    fps = cap.get(cv2.CAP_PROP_FPS)
    start, stop = round(43*fps), round(46*fps)
    cap.set(cv2.CAP_PROP_POS_FRAMES, start)
    frames = []
    for _ in range(start,stop):
        ok, frame = cap.read()
        if not ok:
            raise ValueError("Incomplete source window")
        frames.append(frame)
    cap.release()
    centers = {}
    for direction in (1,-1):
        follow(frames,1062-start,(491,170,33,29),direction,centers)
    writer = cv2.VideoWriter(str(args.output),cv2.VideoWriter_fourcc(*"mp4v"),fps,(1120,480))
    if not writer.isOpened():
        raise RuntimeError("Video writer unavailable")
    for i,frame in enumerate(frames):
        cx,cy = centers[i]
        x,y = int(np.clip(cx-101,0,648)), int(np.clip(cy-80,0,120))
        crop = cv2.resize(frame[y:y+360,x:x+202],(270,480))
        writer.write(np.hstack((frame,crop)))
    writer.release()
    print("frames",len(frames),"distinct camera positions",len(set(centers.values())))


if __name__ == "__main__":
    main()

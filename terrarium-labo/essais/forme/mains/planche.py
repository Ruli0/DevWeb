import sys, glob, cv2, numpy as np
d, out, cols = sys.argv[1], sys.argv[2], int(sys.argv[3]); y0, y1 = int(sys.argv[4]), int(sys.argv[5])  # recadrage vertical (px sur 960)
fs = sorted(glob.glob(d + '/f*.png')); ims = [cv2.imread(f)[y0:y1] for f in fs]
rows = []
for i in range(0, len(ims), cols):
    r = ims[i:i + cols]; r += [np.zeros_like(ims[0])] * (cols - len(r)); rows.append(np.hstack(r))
cv2.imwrite(out, np.vstack(rows))

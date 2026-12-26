"""Dependency-light color-contrast segmentation fallback and Feret estimate."""
import base64
import io
import math
from collections import deque

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from pathlib import Path

MODEL_PATH = Path(__file__).resolve().parents[2] / "artifacts" / "lesion_segmentation_isic2017.onnx"
_session = None


def _segment_dermoscopy(image):
    global _session
    try:
        import onnxruntime as ort
    except ImportError:
        return None
    if not MODEL_PATH.exists():
        return None
    if _session is None:
        _session = ort.InferenceSession(str(MODEL_PATH), providers=["CPUExecutionProvider"])
    resized = image.convert("RGB").resize((256, 256), Image.Resampling.BILINEAR)
    arr = np.asarray(resized, dtype=np.float32) / 255.0
    arr = (arr - np.array([.485,.456,.406],dtype=np.float32)) / np.array([.229,.224,.225],dtype=np.float32)
    tensor = np.transpose(arr, (2,0,1))[None,...].astype(np.float32)
    logits = _session.run(None, {_session.get_inputs()[0].name:tensor})[0][0,0]
    prob = 1.0 / (1.0 + np.exp(-logits))
    # Model is calibrated for a single dermoscopic lesion. Keep its main mask.
    mask = Image.fromarray((prob >= .5).astype(np.uint8)*255).resize(image.size, Image.Resampling.NEAREST)
    return np.asarray(mask) > 127


def analyze_lesions(image: Image.Image, quality_info=None, image_type="phone", predicted_class_id=None):
    """Find contrasting regions, crop each, and measure its maximum Feret diameter.

    Classical fallback only. It does not claim clinical-grade segmentation or
    physical calibration; a scale reference must be manually calibrated first.
    """
    if quality_info and quality_info.get("is_blurry"):
        return {"status": "retake", "message": "This photo appears blurry. Please retake it in focus with even lighting.", "lesions": []}
    if quality_info and quality_info.get("is_poorly_lit"):
        return {"status": "retake", "message": "Lighting or contrast is too poor for a dependable outline. Retake the photo in bright, even light without shadows.", "lesions": []}

    rgb_image = image.convert("RGB")
    scale = min(1.0, 512 / max(rgb_image.size))
    small = rgb_image.resize((max(32, round(rgb_image.width*scale)), max(32, round(rgb_image.height*scale))), Image.Resampling.BILINEAR)
    acne_mode = predicted_class_id == "acne"
    if acne_mode:
        # Acne is often many small papules, unlike ISIC's single large lesion.
        # Detect locally redder spots against the blurred local skin tone.
        colors=np.asarray(small,dtype=np.float32)
        redness=colors[:,:,0]-(colors[:,:,1]+colors[:,:,2])*.5
        smooth=Image.fromarray(np.uint8(np.clip(colors,0,255))).filter(ImageFilter.GaussianBlur(13))
        local=np.asarray(smooth,dtype=np.float32)
        local_red=local[:,:,0]-(local[:,:,1]+local[:,:,2])*.5
        delta=redness-local_red
        # Lower threshold to retain faint papules; the component size/shape
        # filters below remove isolated texture and long hair/shadow streaks.
        raw=Image.fromarray(((delta>6)&(colors[:,:,0]>82)).astype(np.uint8)*255)
        raw=raw.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))
        mask=np.asarray(raw)>127
        method="acne_spot_candidate"
    else:
        model_mask = _segment_dermoscopy(rgb_image)
        if model_mask is None:
            return {"status":"model_unavailable", "message":"The dermoscopy segmentation model is not available. Check the downloaded model file and restart the server.", "lesions":[]}
        mask = np.asarray(Image.fromarray(model_mask.astype(np.uint8)*255).resize(small.size, Image.Resampling.NEAREST)) > 127
        method="unet_dermoscopy" if image_type == "dermoscopy" else "unet_out_of_domain"
    height, width = mask.shape
    seen = np.zeros(mask.shape, dtype=bool)
    min_area = max(3, int(width*height*(0.000025 if acne_mode else 0.001)))
    max_area = int(width*height*(0.003 if acne_mode else 0.80))
    components = []
    for sy, sx in zip(*np.where(mask & ~seen)):
        if seen[sy, sx]:
            continue
        seen[sy, sx] = True
        q = deque([(int(sy), int(sx))]); points=[]
        while q:
            y,x=q.popleft(); points.append((x,y))
            for ny,nx in ((y-1,x),(y+1,x),(y,x-1),(y,x+1)):
                if 0 <= ny < height and 0 <= nx < width and mask[ny,nx] and not seen[ny,nx]:
                    seen[ny,nx]=True; q.append((ny,nx))
        if min_area <= len(points) <= max_area:
            if acne_mode:
                xs=[p[0] for p in points]; ys=[p[1] for p in points]
                bw=max(xs)-min(xs)+1; bh=max(ys)-min(ys)+1
                aspect=max(bw/bh,bh/bw)
                fill=len(points)/(bw*bh)
                # Reject hair-like streaks, shadow edges and sparse regions.
                if aspect > 3.0 or fill < 0.16:
                    continue
            components.append(points)
    components.sort(key=len, reverse=True)
    if not components:
        return {"status":"not_detected", "method":"unet_candidate", "message":"Automatic segmentation did not find a reliable boundary. Retake a closer, evenly lit photo or trace the lesion manually below.", "lesions":[]}

    results=[]
    full_overlay=rgb_image.copy()
    full_draw=ImageDraw.Draw(full_overlay)
    factor=rgb_image.width/small.width
    for points in components[:80 if acne_mode else 3]:
        xs=np.fromiter((p[0] for p in points), dtype=np.int32); ys=np.fromiter((p[1] for p in points), dtype=np.int32)
        x0s,x1s=int(xs.min()),int(xs.max()); y0s,y1s=int(ys.min()),int(ys.max())
        if (x1s-x0s+1) < 5 or (y1s-y0s+1) < 5:
            continue
        # Monotonic-chain convex hull gives a stable visible boundary and lets
        # us compute the longest chord across the segmented contour.
        unique=sorted(set(points))
        def cross(o,a,b): return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
        lower=[]
        for p in unique:
            while len(lower)>=2 and cross(lower[-2],lower[-1],p)<=0: lower.pop()
            lower.append(p)
        upper=[]
        for p in reversed(unique):
            while len(upper)>=2 and cross(upper[-2],upper[-1],p)<=0: upper.pop()
            upper.append(p)
        hull=lower[:-1]+upper[:-1]
        if len(hull)<3: continue
        best=(0.0,hull[0],hull[0])
        for i,a in enumerate(hull):
            for b in hull[i+1:]:
                d2=(a[0]-b[0])**2+(a[1]-b[1])**2
                if d2>best[0]: best=(d2,a,b)
        pad_s=max(3, int(max(x1s-x0s+1,y1s-y0s+1)*.12))
        ox=max(0,x0s-pad_s); oy=max(0,y0s-pad_s); ex=min(width,x1s+pad_s+1); ey=min(height,y1s+pad_s+1)
        (ax,ay),(bx,by)=best[1],best[2]
        diameter_small=math.sqrt(best[0])
        crop=rgb_image.crop((int(ox*factor),int(oy*factor),min(rgb_image.width,int(ex*factor)),min(rgb_image.height,int(ey*factor))))
        draw=ImageDraw.Draw(crop)
        coords=[(int(x*factor-ox*factor),int(y*factor-oy*factor)) for x,y in hull]
        draw.polygon(coords, outline=(0,255,100), width=max(2,round(factor)))
        draw.line((int(ax*factor-ox*factor),int(ay*factor-oy*factor),int(bx*factor-ox*factor),int(by*factor-oy*factor)), fill=(255,70,40), width=max(2,round(factor)))
        full_coords=[(int(x*factor),int(y*factor)) for x,y in hull]
        full_draw.polygon(full_coords, outline=(0,255,100), width=max(2,round(factor)))
        p1=(int(ax*factor),int(ay*factor));p2=(int(bx*factor),int(by*factor))
        full_draw.line((p1,p2),fill=(255,70,40),width=max(2,round(factor)))
        label_xy=(int(x0s*factor),max(0,int(y0s*factor)-18))
        full_draw.text(label_xy,str(len(results)+1),fill=(255,255,255),stroke_width=2,stroke_fill=(0,0,0))
        out=io.BytesIO(); crop.save(out,format="JPEG",quality=88)
        results.append({"diameter_px":round(diameter_small*factor,1),"diameter_mm":None,"crop_data_url":"data:image/jpeg;base64,"+base64.b64encode(out.getvalue()).decode("ascii")})
    if not results:
        return {"status":"not_detected", "message":"No reliable lesion boundary detected. Retake a clear, evenly lit close-up with the area in focus.", "lesions":[]}
    if acne_mode:
        method_note = "Automatic acne spot candidates based on local redness. Check the outlines; shadows, hair, and redness can cause misses or false positives."
    elif image_type == "dermoscopy":
        method_note = "Automatic dermoscopy segmentation. Review the boundary before relying on the measurement."
        method = "unet_dermoscopy"
    else:
        method_note = "Automatic candidate only: this model was trained on dermoscopy images, so its phone-photo boundary may be inaccurate. Review or trace the lesion below."
        method = "unet_out_of_domain"
    if acne_mode: method="acne_spot_candidate"
    overlay_out=io.BytesIO();full_overlay.save(overlay_out,format="JPEG",quality=90)
    overlay_url="data:image/jpeg;base64,"+base64.b64encode(overlay_out.getvalue()).decode("ascii")
    return {"status":"detected","method":method,"message":method_note+" Each diameter is in pixels. Real size cannot be determined without a known-size reference object placed beside the lesion at the same camera distance.","marked_image_data_url":overlay_url,"lesions":results}

"""
Pré-processamento de imagem de documento/foto antes do VLM.
Truques garimpados (doc-ocr):
- Strip EXIF/metadata (GPS, autor) — PII está no metadata, não só nos pixels
- Perspective crop (homografia) via maior contorno
- grayscale → dividir por Gaussian blur grande (bg removal) → CLAHE(2.0, 8x8)
- denoise leve
- Nunca flip/rotate em documento (quebra texto)
"""
import cv2
import numpy as np


def strip_metadata(img_path: str, out_path: str) -> str:
    """Re-encoda a imagem removendo EXIF/metadata. Salva sem metadata."""
    img = cv2.imread(img_path)
    cv2.imwrite(out_path, img, [cv2.IMWRITE_JPEG_QUALITY, 95])
    return out_path


def perspective_crop(img: np.ndarray) -> np.ndarray:
    """Recorta a região do documento via maior contorno quadrilátero."""
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if len(img.shape) == 3 else img
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    edged = cv2.Canny(blur, 75, 200)
    contours, _ = cv2.findContours(edged, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    contours = sorted(contours, key=cv2.contourArea, reverse=True)[:5]
    for c in contours:
        peri = cv2.arcLength(c, True)
        approx = cv2.approxPolyDP(c, 0.02 * peri, True)
        if len(approx) == 4 and cv2.contourArea(c) > img.shape[0] * img.shape[1] * 0.1:
            pts = approx.reshape(4, 2).astype(np.float32)
            # ordenar: tl, tr, br, bl
            s = pts.sum(axis=1)
            diff = np.diff(pts, axis=1).reshape(-1)
            tl = pts[np.argmin(s)]
            br = pts[np.argmax(s)]
            tr = pts[np.argmin(diff)]
            bl = pts[np.argmax(diff)]
            w = int(max(np.linalg.norm(br - tl), np.linalg.norm(tr - bl)))
            h = int(max(np.linalg.norm(tr - tl), np.linalg.norm(br - bl)))
            dst = np.array([[0, 0], [w, 0], [w, h], [0, h]], dtype=np.float32)
            M = cv2.getPerspectiveTransform(np.array([tl, tr, br, bl]), dst)
            return cv2.warpPerspective(img, M, (w, h))
    return img  # sem contorno: manda crua


def enhance_document(img: np.ndarray) -> np.ndarray:
    """Denoise + bg removal + CLAHE. Para documento/foto de papel."""
    if len(img.shape) == 3:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    else:
        gray = img.copy()
    # denoise leve
    denoised = cv2.fastNlMeansDenoising(gray, None, h=10, templateWindowSize=7, searchWindowSize=21)
    # divisão por fundo (Gaussian blur grande) — remove sombra/iluminação irregular
    bg = cv2.GaussianBlur(denoised, (0, 0), sigmaX=25, sigmaY=25)
    bg = np.maximum(bg, 1)
    norm = cv2.divide(denoised, bg, scale=255)
    # CLAHE
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(norm.astype(np.uint8))
    return enhanced


def preprocessar(foto_path: str, out_path: str = None) -> np.ndarray:
    """Pipeline completo: ler → perspective crop → enhance. Salva se out_path."""
    img = cv2.imread(foto_path)
    img = perspective_crop(img)
    enhanced = enhance_document(img)
    if out_path:
        cv2.imwrite(out_path, enhanced)
    return enhanced


def tiling(img: np.ndarray, tile_size: int = 640, overlap: float = 0.25) -> list[tuple]:
    """Gera tiles com overlap. Retorna lista de (x, y, w, h)."""
    h, w = img.shape[:2]
    stride = int(tile_size * (1 - overlap))
    tiles = []
    for y in range(0, max(h - tile_size, 1) + 1, stride):
        for x in range(0, max(w - tile_size, 1) + 1, stride):
            x2 = min(x + tile_size, w)
            y2 = min(y + tile_size, h)
            tiles.append((x, y, x2 - x, y2 - y))
    return tiles


def vista_global(img: np.ndarray, max_lado: int = 1024) -> np.ndarray:
    """Downscale da imagem inteira para vista global (layout)."""
    h, w = img.shape[:2]
    escala = max_lado / max(h, w)
    if escala < 1:
        return cv2.resize(img, (int(w * escala), int(h * escala)), interpolation=cv2.INTER_AREA)
    return img


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        out = preprocessar(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
        print(f"OK shape={out.shape}")

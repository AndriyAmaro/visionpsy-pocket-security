# Latência por pilar (medida local)

Hardware: GPU NVIDIA GeForce RTX 4050 Laptop GPU, 6141 MiB · RAM total 31025 MB · llama-server (llama.cpp, GGUF Q4_K_M, --jinja, temperature=0)
Modelo: QVAC VisionPsy2-850M (GGUF Q4 imatrix 464MB + mmproj Q8 109MB)

| Pilar | Média | ± desvio | n (chamadas) |
|:--|--:|--:|--:|
| Tarja PII (por documento) | 100.69s | 38.67s | 6 |
| Detector de golpe (por print) | 3.94s | 0.69s | 6 |
| Confere boleto (por foto) | 6.1s | 6.19s | 3 |

Tempos brutos: PII [96.95, 150.87, 132.5, 93.63, 91.05, 39.12] · golpe [4.64, 3.31, 4.45, 3.31, 4.62, 3.33] · boleto [13.25, 2.54, 2.52]

Nota aparelho: medido em RTX 4050 6GB (GPU de notebook). Em CPU-only o tempo sobe ~3-5x. Em celular Android via llama.cpp mobile com Snapdragon flagship, estimar 2-4x o da 4050 por imagem (o gargalo é o prefill da imagem, ~600 image tokens). Declarado como estimate honesto — não medimos em aparelho físico neste ambiente.

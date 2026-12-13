#!/bin/bash
# Gera o personagem de exemplo (../exemplo/viajante.txt): homem adulto genérico, vestido (figurino_exemplo.py).
# Precisa do Python do Blender 4.5 com bpy (BLENDER_PY, padrão: python3) e de numpy. Uso: motores/personagens/gerador/gera_exemplo.sh [saída.txt]
set -e
AQUI=$(cd "$(dirname "$0")" && pwd); PY=${BLENDER_PY:-python3}; OUT=${1:-$AQUI/../exemplo/viajante.txt}
TMP=$(mktemp -d); mkdir -p "$(dirname "$OUT")"
cd "$AQUI/scripts"
B="relevo=1 cor_esclera=D2C9BE cilios=malha cilios_arco=1 mucosa=1 pano_pele_sob=1"   # pano_pele_sob: roupa em camadas (camadas/*.py)
# viajante: 1,77 m, pele média, cabelo castanho curto (casca + cartões do gerador, sem penteado), olhos castanho-esverdeados
"$PY" humano_makehuman.py ../assets/pessoa/makehuman-base.obj.gz "$TMP/viajante.glb" extra=extra.py $B \
  perfil=homem altura=1.77 traje=aventureiro papel=exemplo cabelo=4A3324 pele=B98466 idade=0.2 cor_iris=5A5232 sobrancelha=3A2A1E \
  cor_esclera=D8D0C4 cilios_comp=0.6 cilios_n=50 cor_mucosa=A87068 sob_forma=1.2,0.0,-0.0062,1.3 sob_q=0.5,0.6,0.25,0.95,0.0,0.75 rosto=ajuste \
  rf_olho=0.01 rf_nariz=0.5 rf_ponta_redonda=0.15 rf_labio=0.4 rf_queixo=0.7 rf_face=0.0 rf_mandibula=0.5 sorriso_max=0.7 braco_x=0.09 antebraco_x=0.11 \
  > "$TMP/log.txt" 2>&1 || { tail -40 "$TMP/log.txt"; exit 1; }
"$PY" compactar_glb.py "$TMP/viajante.glb" "$TMP/viajante-c.glb" >> "$TMP/log.txt" 2>&1
base64 -w0 "$TMP/viajante-c.glb" > "$OUT"                                               # o GLB vai em base64 (.txt): hospedagens que não servem .glb
echo "ok: $OUT ($(stat -c %s "$OUT") bytes; log em $TMP/log.txt)"

#!/usr/bin/env bash
# Gera as evidências do relato do Lab 2 (Seção 8) em saidas/:
#
#   bateria.txt        banco de testes completo (bateria_erros.py): os 7 erros
#                      da referência, os 13 válidos e os casos próprios,
#                      sempre com a saída da referência ao lado
#   erros/             os 7 casos da Seção 6, um arquivo por compilador:
#                      <caso>.nosso.txt e <caso>.referencia.txt
#   tipos.txt          rastro da síntese de tipos (--tipos), com exemplos de
#                      coerção, escopo, char (Desafio 6.1) e rejeição
#   desafio_6_4.txt    auditoria da regra de soma da IA (Desafio 6.4):
#                      tabela dos 16 pares e programas executados no MEPA
#
# Requisitos: Python 3 + PLY; JDK 8+ para a referência (sem Java, a bateria
# roda com --sem-referencia e marca a referência como indisponível).
# Uso:  ./gerar_saidas.sh

set -u
cd "$(dirname "$0")"

OUT=saidas
REF=../lab1_tds/ref_uc.py
rm -rf "$OUT"
mkdir -p "$OUT/erros"

echo "Bateria gerada por gerar_saidas.sh em $(date '+%Y-%m-%d %H:%M')" > "$OUT/bateria.txt"
echo "\$ python3 bateria_erros.py" >> "$OUT/bateria.txt"
python3 bateria_erros.py >> "$OUT/bateria.txt" 2>&1
rc=$?

for f in ../uc-full/examples/errors/*.uc; do
    nome=$(basename "$f" .uc)
    python3 lab2_semantica.py "$f" > /dev/null 2> "$OUT/erros/$nome.nosso.txt"
    python3 "$REF" "$f" > /dev/null 2> "$OUT/erros/$nome.referencia.txt"
done

{
    echo "Rastro da sintese de tipos (--tipos): cada linha e um p[0] sintetizado"
    for f in exemplos/coercao_int_float.uc exemplos/char_aritmetica.uc \
             exemplos/char_recebe_int.uc \
             exemplos/escopo_offsets.uc exemplos/registro_campos.uc \
             exemplos/erro_soma_bool.uc exemplos/erro_if_int.uc; do
        echo
        echo "\$ cat $f"
        grep -v '^//' "$f"
        echo "\$ python3 lab2_semantica.py --tipos $f"
        python3 lab2_semantica.py --tipos "$f" 2>&1
        echo "[codigo de saida: $?]"
    done
} > "$OUT/tipos.txt"

{
    echo "\$ python3 desafios/auditoria_expr_plus.py"
    python3 desafios/auditoria_expr_plus.py 2>&1
} > "$OUT/desafio_6_4.txt"

find . -name __pycache__ -prune -exec rm -rf {} +
tail -1 "$OUT/bateria.txt"
echo "Gravado: $OUT/bateria.txt, $OUT/erros/, $OUT/tipos.txt, $OUT/desafio_6_4.txt"
exit $rc

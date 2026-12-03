#!/usr/bin/env bash
# Gera as evidências do relato do Lab 3 (Seção 8) em saidas/:
#
#   fib.txt                 Seção 6: fib.uc compilado e executado no MEPA com as
#                           entradas 1, 10 e 20 (código, pilha, remendos e saídas),
#                           e o mesmo programa pela referência
#   fib.mvpOutput.txt       código gerado para fib.uc (nosso)
#   fib.referencia.txt      código gerado para fib.uc (referência, como a IDE mostra)
#   fib.referencia.mepa     o mesmo, convertido para o formato do MEPA
#   testes.txt              testes_integracao.py (Fibonacci, controle de fluxo,
#                           regressão dos Labs 1 e 2, uc-full, desafios)
#   comparacao.txt          comparação sistemática com a referência (comparar.py)
#   depuracao.txt           tabelas de depuração do MEPA (--debug)
#   armadilhas.txt          os bugs do roteiro reintroduzidos e executados
#   desafio_5_1.txt         backpatch x pilha de rótulos, lado a lado
#   desafio_5_3.txt         auditoria do emit_marked/patch da IA
#
# Requisitos: Python 3 + PLY; JDK 8+ para a referência.
# Uso:  ./gerar_saidas.sh

set -u
cd "$(dirname "$0")"

OUT=saidas
MEPA=../lab1_tds/mepa/mepa_pt.py
REF=../lab1_tds/ref_uc.py
rm -rf "$OUT"
mkdir -p "$OUT"

{
    echo "\$ cat fib.uc"
    cat fib.uc
    echo
    echo "\$ python3 lab3_gerador.py --pilha --remendos fib.uc > $OUT/fib.mvpOutput.txt"
    python3 lab3_gerador.py --pilha --remendos fib.uc > "$OUT/fib.mvpOutput.txt"
    echo "[codigo de saida: $?]"
    echo "\$ cat $OUT/fib.mvpOutput.txt"
    cat "$OUT/fib.mvpOutput.txt"
    for n in 1 10 20; do
        echo
        echo "\$ echo $n | python3 $MEPA --progfile $OUT/fib.mvpOutput.txt --silent"
        echo "$n" | python3 "$MEPA" --progfile "$OUT/fib.mvpOutput.txt" --silent 2>&1 | cat -s
    done
    echo
    echo "# Referência (uc-full), para comparação:"
    echo "\$ python3 $REF fib.uc > $OUT/fib.referencia.txt"
    python3 "$REF" fib.uc > "$OUT/fib.referencia.txt"
    python3 "$REF" --mepa fib.uc > "$OUT/fib.referencia.mepa"
    for n in 1 10 20; do
        echo "\$ echo $n | python3 $MEPA --progfile $OUT/fib.referencia.mepa --silent"
        echo "$n" | python3 "$MEPA" --progfile "$OUT/fib.referencia.mepa" --silent 2>&1 | cat -s
    done
} > "$OUT/fib.txt" 2>&1

python3 testes_integracao.py > "$OUT/testes.txt" 2>&1
rc=$?

{
    echo "\$ python3 comparar_referencia.py --entrada 10 fib.uc"
    python3 comparar_referencia.py --entrada 10 fib.uc
    echo "\$ python3 comparar_referencia.py exemplos/*.uc ../uc-full/examples/*.uc"
    python3 comparar_referencia.py exemplos/*.uc ../uc-full/examples/*.uc
} > "$OUT/comparacao.txt" 2>&1

{
    echo "Tabelas de depuração do MEPA (--debug): i = instrução, s = topo da pilha"
    for caso in "exemplos/if_else.uc -5" "exemplos/dois_breaks.uc 3" "fib.uc 1"; do
        set -- $caso
        echo
        echo "\$ python3 lab3_gerador.py $1 > /tmp/prog.mepa"
        echo "\$ echo $2 | python3 $MEPA --progfile /tmp/prog.mepa --silent --debug"
        python3 lab3_gerador.py "$1" > "$OUT/.prog.mepa"
        echo "$2" | python3 "$MEPA" --progfile "$OUT/.prog.mepa" --silent --debug 2>&1 | cat -s
    done
    rm -f "$OUT/.prog.mepa"
} > "$OUT/depuracao.txt"

python3 desafios/armadilhas.py > "$OUT/armadilhas.txt" 2>&1
python3 desafios/desafio_5_1.py > "$OUT/desafio_5_1.txt" 2>&1
python3 desafios/auditoria_backpatch.py > "$OUT/desafio_5_3.txt" 2>&1

find . .. -maxdepth 2 -name __pycache__ -prune -exec rm -rf {} +
tail -1 "$OUT/testes.txt"
echo "Gravado em $OUT/: $(ls $OUT | tr '\n' ' ')"
exit $rc

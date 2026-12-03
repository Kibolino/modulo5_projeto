#!/usr/bin/env bash
# Gera as saídas usadas como evidência no relato (Seções 11 e 13 do roteiro).
#
#   saidas/terminal.txt      comandos e saídas, passo a passo, executando no
#                            MEPA 5.0 oficial (mepa/mepa_pt.py)
#   saidas/comparacao.txt    comparar.py: nosso x referência (../uc-full) em
#                            todos os exemplos, com execução no MEPA
#   saidas/nosso/            mvpOutput.txt gerado pelo lab1_tds.py
#   saidas/referencia/       mvpOutput.txt gerado pelo compilador de referência
#                            (o "par" pedido na Seção 13)
#
# Requisitos: Python 3 + PLY, JDK 8+ (para a referência).
# Uso:  ./gerar_saidas.sh

set -u
cd "$(dirname "$0")"

MEPA=mepa/mepa_pt.py
OUT=saidas
LOG=$OUT/terminal.txt

rm -rf "$OUT"
mkdir -p "$OUT/nosso" "$OUT/referencia"

# Awk da Seção 11.1: junta o rótulo isolado da referência à instrução seguinte.
AWK_11_1='/^[[:space:]]*L[0-9]+:[[:space:]]*$/ {p=$1; next} {if (p!="") {sub(/^[[:space:]]*/,""); print p" "$0} else print; p=""}'

titulo() { printf '\n==================== %s ====================\n\n' "$1"; }

mepa() {  # $1 = arquivo de programa, $2 = entrada para LEIT (opcional)
    if [ -n "${2:-}" ]; then
        echo "\$ echo $2 | python3 $MEPA --progfile $1 --silent"
        echo "$2" | python3 "$MEPA" --progfile "$1" --silent 2>&1 | cat -s
    else
        echo "\$ python3 $MEPA --progfile $1 --silent"
        python3 "$MEPA" --progfile "$1" --silent 2>&1 < /dev/null | cat -s
    fi
}

tokens() {  # $1 = exemplo
    echo "\$ python3 lab1_tds.py --tokens exemplos/$1.uc"
    python3 lab1_tds.py --tokens "exemplos/$1.uc" 2>&1
    echo "[codigo de saida: $?]"
    echo
}

compila() {  # $1 = exemplo, $2 = entrada (opcional): compila, mostra e executa
    local mvp="$OUT/nosso/$1.mvpOutput.txt" err rc
    err=$(mktemp)
    echo "\$ python3 lab1_tds.py exemplos/$1.uc > $mvp"
    python3 lab1_tds.py "exemplos/$1.uc" > "$mvp" 2> "$err"
    rc=$?
    cat "$err"
    rm -f "$err"
    echo "[codigo de saida: $rc]"
    if [ $rc -ne 0 ]; then
        rm -f "$mvp"
        echo
        return
    fi
    echo "\$ cat $mvp"
    cat "$mvp"
    mepa "$mvp" "${2:-}"
}

nosso() {  # $1 = exemplo: grava o mvpOutput.txt do nosso (silencioso)
    local mvp="$OUT/nosso/$1.mvpOutput.txt"
    if ! python3 lab1_tds.py "exemplos/$1.uc" > "$mvp" 2> "$mvp.erro"; then
        mv "$mvp.erro" "$OUT/nosso/$1.erro.txt"
        rm -f "$mvp"
    fi
    rm -f "$mvp.erro"
}

referencia() {  # $1 = exemplo: grava o mvpOutput.txt da referência (silencioso)
    local mvp="$OUT/referencia/$1.mvpOutput.txt"
    if ! python3 ref_uc.py "exemplos/$1.uc" > "$mvp" 2> "$mvp.erro"; then
        mv "$mvp.erro" "$OUT/referencia/$1.erro.txt"
        rm -f "$mvp"
    else
        rm -f "$mvp.erro"
    fi
}

{
    echo "Saidas geradas por gerar_saidas.sh em $(date '+%Y-%m-%d %H:%M')"
    echo "Python: $(python3 --version 2>&1) | PLY: $(python3 -c 'import ply; print(ply.__version__)' 2>&1)"
    echo "Java:   $(env -u JAVA_TOOL_OPTIONS java -version 2>&1 | head -1)"
    echo "MEPA:   $MEPA (interpretador oficial 5.0 fornecido pela disciplina)"

    titulo "PASSO 1 - analisador lexico"
    tokens passo1_tokens
    tokens passo1_operadores
    tokens passo1_erro_lexico

    titulo "PASSO 2 - expressoes"
    compila passo2_precedencia
    compila passo2_expressoes

    titulo "PASSO 3 - declaracoes, atribuicao, escrita e blocos"
    compila passo3_decl
    compila passo3_atribuicao
    compila passo3_blocos
    compila passo3_escopo

    titulo "PASSO 4 - comando condicional"
    compila passo4_if_else_pos
    compila passo4_if_else_neg
    compila passo4_if_aninhado
    compila passo4_dangling_else
    compila passo4_bool

    titulo "PASSO 5 - laco e break"
    compila passo5_while
    compila passo5_break
    compila passo5_break_aninhado
    compila passo5_else_if

    titulo "DESAFIO 4.1 - do-while"
    compila desafio41_do_while
    compila desafio41_do_while_break

    titulo "DESAFIO 4.2 - read e blocos (fib.uc com entrada 10: esperado 10 e 55)"
    compila fib 10

    titulo "DESAFIO 4.3 - comparacao estruturada (ver desafios/desafio_4_3_comparacao.md)"
    echo "\$ python3 comparar.py ../uc-full/examples/bool_expr.uc"
    python3 comparar.py ../uc-full/examples/bool_expr.uc 2>&1

    titulo "DESAFIO 4.4 - auditoria do while gerado por IA (ver desafios/desafio_4_4_auditoria.md)"
    echo "\$ python3 desafios/auditoria_ia.py"
    python3 desafios/auditoria_ia.py 2>&1

    titulo "ERROS (mensagem com linha, sem KeyError, sem traceback)"
    compila passo1_erro_lexico
    compila passo3_erro_nao_declarada
    compila passo3_erro_atribuicao
    compila passo3_erro_redeclarada
    compila passo3_erro_tipos
    compila passo4_erro_condicao
    compila passo5_break_fora
    compila erro_sintatico

    titulo "REFERENCIA - pipeline da Secao 11.1 (rotulo em linha propria + awk)"
    echo "\$ python3 ref_uc.py exemplos/passo5_while.uc > $OUT/referencia/passo5_while.mvpOutput.txt"
    python3 ref_uc.py exemplos/passo5_while.uc > "$OUT/referencia/passo5_while.mvpOutput.txt"
    echo "\$ cat $OUT/referencia/passo5_while.mvpOutput.txt"
    cat "$OUT/referencia/passo5_while.mvpOutput.txt"
    echo "\$ awk '...secao 11.1...' $OUT/referencia/passo5_while.mvpOutput.txt > $OUT/referencia/passo5_while.mepa"
    awk "$AWK_11_1" "$OUT/referencia/passo5_while.mvpOutput.txt" > "$OUT/referencia/passo5_while.mepa"
    mepa "$OUT/referencia/passo5_while.mepa"
    echo
    echo "# O awk perde um rotulo quando dois aparecem seguidos (fim de ifs aninhados):"
    python3 ref_uc.py exemplos/passo4_if_aninhado.uc > "$OUT/referencia/passo4_if_aninhado.mvpOutput.txt"
    echo "\$ awk '...secao 11.1...' $OUT/referencia/passo4_if_aninhado.mvpOutput.txt > $OUT/referencia/passo4_if_aninhado.mepa"
    awk "$AWK_11_1" "$OUT/referencia/passo4_if_aninhado.mvpOutput.txt" > "$OUT/referencia/passo4_if_aninhado.mepa"
    mepa "$OUT/referencia/passo4_if_aninhado.mepa"
    echo "# ref_uc.py --mepa faz a mesma conversao, mas insere NADA nesse caso:"
    echo "\$ python3 ref_uc.py --mepa exemplos/passo4_if_aninhado.uc > $OUT/referencia/passo4_if_aninhado.mepa"
    python3 ref_uc.py --mepa exemplos/passo4_if_aninhado.uc > "$OUT/referencia/passo4_if_aninhado.mepa"
    mepa "$OUT/referencia/passo4_if_aninhado.mepa"

    titulo "DIVERGENCIAS DE SEMANTICA (nosso x referencia, no MEPA oficial)"
    echo "\$ python3 comparar.py exemplos/passo5_break.uc exemplos/desafio41_do_while_break.uc exemplos/limitacao_nosso_amem_if.uc exemplos/limitacao_ref_blocos.uc"
    python3 comparar.py exemplos/passo5_break.uc exemplos/desafio41_do_while_break.uc \
        exemplos/limitacao_nosso_amem_if.uc exemplos/limitacao_ref_blocos.uc 2>&1
} 2>&1 | tee "$LOG"

# Par de saídas (Seção 13) para todos os programas de teste (os dois
# arquivos só de tokens do Passo 1 não são programas e ficam de fora).
for f in exemplos/*.uc; do
    nome=$(basename "$f" .uc)
    case "$nome" in passo1_tokens|passo1_operadores) continue ;; esac
    nosso "$nome"
    referencia "$nome"
done
rm -f "$OUT"/referencia/*.mepa

# Comparação completa: nossos exemplos + exemplos do uc-full.
echo "Comparacao gerada por gerar_saidas.sh em $(date '+%Y-%m-%d %H:%M')" > "$OUT/comparacao.txt"
echo "\$ python3 comparar.py exemplos/*.uc ../uc-full/examples/*.uc ../uc-full/examples/errors/*.uc" >> "$OUT/comparacao.txt"
python3 comparar.py exemplos/*.uc ../uc-full/examples/*.uc ../uc-full/examples/errors/*.uc \
    >> "$OUT/comparacao.txt" 2>&1
echo
echo "Gravado: $LOG, $OUT/comparacao.txt, $OUT/nosso/, $OUT/referencia/"

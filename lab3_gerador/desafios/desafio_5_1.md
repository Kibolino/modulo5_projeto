# Desafio 5.1: backpatch contra alocação antecipada

`lab3_gerador.py` implementa `if` e `if-else` das duas formas, no mesmo arquivo (seção 6):

| Técnica | Como ligar | O que `IFS` guarda |
|---|---|---|
| **Backpatch** (padrão) | `python3 lab3_gerador.py prog.uc` | listas de **índices** de instruções pendentes: `{'falses': [...], 'exits': [...]}` |
| **Pilha de rótulos** (Lab 1) | `python3 lab3_gerador.py --rotulos prog.uc` | **nomes** de rótulos alocados antes: `{'l1': 'L1', 'l2': 'L2'}` |

Para gerar a comparação:

```bash
python3 desafios/desafio_5_1.py
```

O script compila `if_else.uc`, `if_aninhado.uc` e `else_if.uc` das duas formas, mostra os códigos lado a lado e executa os dois no MEPA. Os testes de integração (Parte 5) conferem a mesma coisa em todos os programas aceitos de `exemplos/` e de `lab2_semantica/exemplos/`.

## O mesmo programa, as duas técnicas

Trecho de `exemplos/if_aninhado.uc` (`if (a == 1) if (b == 1) print(11); else print(10); else print(0);`):

```
    backpatch                    pilha de rótulos (--rotulos)
    CMIG    ; ==                 CMIG    ; ==
    DSVF L3                      DSVF L1        *
    CRVL 0,4    ; b              CRVL 0,4    ; b
    CRCT 1                       CRCT 1
    CMIG    ; ==                 CMIG    ; ==
    DSVF L1                      DSVF L3        *
    CRCT 11                      CRCT 11
    IMPR                         IMPR
    DSVS L2                      DSVS L4        *
L1: CRCT 10                  L3: CRCT 10        *
```

As **instruções são as mesmas**: depois de renumerar os rótulos pela ordem de aparição, as duas listas são idênticas, e as execuções no MEPA também. Só a **numeração** muda.

- Com a pilha de rótulos, o `if` de fora cria `L1` e `L2` **ao começar**, antes do `if` de dentro. Por isso o primeiro `DSVF` do código aponta para `L1`, mesmo que `L1` só apareça bem mais abaixo.
- Com backpatch, um rótulo só nasce **quando a posição dele é alcançada**. O primeiro rótulo posicionado (o fim do `then` interno) é o `L1`, e os rótulos aparecem em ordem crescente no texto.

## A tabela

| Aspecto | Pilha de rótulos | Backpatch |
|---|---|---|
| **Quando o desvio é emitido** | logo depois da condição, **já com o destino**: o nome do rótulo é alocado antes de a posição existir | logo depois da condição, **sem destino** (`arg=None`); o destino é preenchido quando a posição for conhecida |
| **Quando o rótulo nasce** | no `if_head`, antes do corpo; `L1` e `L2` sempre, mesmo se não houver `else` (um rótulo inútil por `if` simples) | só quando a posição é alcançada (`new_label` + `emit_here` + `backpatch`); nenhum rótulo inútil |
| **O que guarda o estado** | nomes de rótulos (`IFS[-1]['l1']`, `['l2']`) | listas de índices de desvios pendentes (`IFS[-1]['falses']`, `['exits']`; `WHILES[-1]['exits']`) |
| **Passagens sobre o código** | uma; o código pode até ser escrito direto na saída, porque quem resolve o nome do rótulo é o carregador do MEPA | uma sobre o programa-fonte, mas o código fica num **buffer** até o fim, porque instruções já emitidas são alteradas depois |
| **Usado por yacc/bison/PLY** | a ação no meio da regra do livro: o bison a transforma num não-terminal vazio (`$@1`), o mesmo truque de `if_head` e `while_start` | a técnica dos livros (Aho et al., Seção 6.7) e dos geradores reais; é como se traduzem `&&` e `\|\|` com curto-circuito (listas *truelist* e *falselist*) |

## Conclusão: quando cada técnica é preferível

**A pilha de rótulos basta quando o alvo tem rótulos simbólicos resolvidos por um montador ou carregador**, como o MEPA, que traduz `L3` em endereço ao ler o programa. É mais simples: nenhum buffer, nenhum remendo, e o código pode sair em fluxo.

**O backpatch é preferível quando:**

- **o alvo exige endereços numéricos**, como em código de máquina sem montador: o nome não serve, e o endereço só existe depois;
- **o número de desvios para o mesmo destino varia:** vários `break` no mesmo laço, ou o curto-circuito de `a && b && c`, em que cada termo falso salta para o mesmo lugar. A lista de pendências cresce naturalmente; com rótulos, seria preciso alocar e propagar o nome antes.
- **o código precisa ficar em memória para outras transformações**, como otimização ou verificação. O buffer estruturado daqui permitiu acrescentar o verificador de pilha da seção 7 sem custo.

No µC compilado para o MEPA, as duas técnicas geram o mesmo código. A diferença está no gerador: com backpatch, nenhum rótulo é criado antes de ter posição, e o estado é feito de índices concretos de instruções, que podem ser conferidos (`patch` protegido, `render` estrito).

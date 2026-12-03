# Desafio 4.4: auditoria de código gerado por IA

O trecho auditado é a regra de `while` proposta por um modelo de linguagem, na Seção 12.4 do roteiro:

```python
def p_stmt_while(p):
    """stmt : WHILE '(' bool ')' stmt"""
    l1 = new_label()
    emit(f"L{l1}:")       # (A)
    emit(f"DSVF L{l2}")   # (B)
    emit(f"DSVS L{l1}")   # (C)
    emit(f"L{l2}:")       # (D)
```

Evidência executável (a partir de `lab1_tds/`):

```bash
python3 desafios/auditoria_ia.py     # usa exemplos/passo5_while.uc; o certo é imprimir 1 2 3 4 5
```

O script monta três versões do nosso compilador, trocando só a tradução do `while`, e executa cada uma no MEPA 5.0 oficial. A saída está registrada em `saidas/terminal.txt`.

| Versão | Resultado |
|---|---|
| 1. Trecho da IA, como está | o compilador quebra: `NameError: name 'l2' is not defined` |
| 2. Trecho da IA com `l2 = new_label()` | compila; o MEPA imprime `1` e aborta: "Valor inválido encontrado durante a interpretação da instrução 13" |
| 3. `lab1_tds.py` (`while_start` + `while_head`) | imprime `1 2 3 4 5` em 64 instruções |

## 1. Os dois erros

### Erro 1: `l2` nunca é criado

As linhas (B) e (D) usam `l2`, mas só `l1` recebe `new_label()`. O Python resolve nomes em tempo de execução, então o arquivo carrega normalmente. O erro só aparece quando um `while` reduz: o compilador termina com `NameError`, sem gerar nada. Programas sem `while` continuam compilando, inclusive todos os testes dos Passos 1 a 4.

### Erro 2: a ordem de emissão

As quatro chamadas a `emit` estão na ação da produção `stmt : WHILE '(' bool ')' stmt`. No PLY, essa ação só roda quando a produção **reduz**, isto é, depois que o código da condição e do corpo já foi emitido. Com o `l2` corrigido, o código da versão 2 fica assim:

```
    CRVL 0,0 ; CRCT 5 ; CMEG      <- condição: deixa 1 na pilha
    CRVL 0,0 ; IMPR ; ...         <- corpo: roda UMA vez, sem teste nenhum
L1: DSVF L2                       (A)(B) desempilha o resultado da condição
    DSVS L1                       (C)     volta para o DSVF, não para o teste
L2: PARA                          (D)
```

Consequências:

- **O corpo executa uma vez antes de qualquer teste.** Um `while (false)` executaria o corpo.
- **`L1` marca o `DSVF`, não o início da condição.** O `DSVS L1` nunca reavalia a condição, então o laço não repete o corpo.
- **O `DSVF` desempilha um valor que não existe.** Na primeira passagem, ele consome o resultado da condição, que ficou na pilha enquanto o corpo rodava. Na segunda, desempilha o que estiver abaixo: aqui é uma posição de memória nunca escrita, e o MEPA aborta na instrução 13, que é o `DSVF`. Com outra memória, poderia seguir em silêncio com um valor qualquer.

Cada emissão tem um lugar certo:

| Emissão | Lugar certo |
|---|---|
| (A) | antes do código da condição |
| (B) | entre a condição e o corpo |
| (C), (D) | depois do corpo |

Só (C) e (D) podem ficar no fim da produção. (A) e (B) precisam de reduções antecipadas: é o "rótulo no meio" da Seção 9, que aqui aparece duas vezes.

## 2. Por que o código parece plausível

- **A ordem no texto está certa.** Lidas de cima para baixo, as linhas `L1:`, `DSVF L2`, `DSVS L1`, `L2:` estão na mesma ordem do padrão da Seção 10.1. Quem confere o trecho contra o padrão do livro vê tudo "no lugar".
- **É a tradução do livro, mas sem os símbolos da gramática.** No livro, a definição dirigida por sintaxe intercala ações e símbolos: `S -> while ( { L1: } B ) { DSVF } S1 { DSVS; L2: }`. Em descida recursiva, como no `case Tag.WHILE` de `Parser.java`, esse código funcionaria, porque as chamadas `bool()` e `stmt()` ficariam entre as emissões. O trecho da IA é essa tradução com as chamadas removidas. A docstring lista os símbolos, mas não diz *quando* a função roda, e é esse detalhe do PLY (Seção 5.2, "Para pensar") que o trecho ignora.
- **O primeiro erro passa por erro de digitação.** `l2` aparece duas vezes e "parece" definido. Nada falha ao carregar o módulo.
- **O segundo erro não quebra a compilação.** Corrigido o `l2`, o compilador gera código sem reclamar, e o defeito só aparece ao **executar** no MEPA. Mesmo assim, o primeiro valor impresso (`1`) está certo, o que reforça a impressão de que "quase funciona".

## 3. Versão correta, comprovada no MEPA

A correção divide a produção para que cada emissão aconteça numa redução no ponto certo. É a implementação do Passo 5 em `lab1_tds.py`:

```python
WHILE_PENDING = []   # (L1, L2) de cada while aberto
LOOP_EXITS = []      # saída do laço mais interno (para o break)

def p_while_start(p):
    """while_start :"""                       # reduz ANTES do código da condição
    l1, l2 = new_label(), new_label()
    emit_label(l1)                           # (A) no lugar certo
    WHILE_PENDING.append((l1, l2))
    LOOP_EXITS.append(l2)

def p_while_head(p):
    """while_head : WHILE '(' while_start bool ')'"""   # reduz ENTRE condição e corpo
    _l1, l2 = WHILE_PENDING[-1]
    emit(f"DSVF {l2}")                       # (B) no lugar certo

def p_stmt_while(p):
    """matched_stmt : while_head matched_stmt
       open_stmt    : while_head open_stmt"""          # reduz DEPOIS do corpo
    l1, l2 = WHILE_PENDING.pop()
    LOOP_EXITS.pop()
    emit(f"DSVS {l1}")                       # (C)
    emit_label(l2)                           # (D)
```

Ela também resolve o que o trecho da IA nem considera:

- **Laços aninhados.** As duplas `(L1, L2)` ficam numa pilha, e não em variáveis locais que se perderiam entre uma redução e outra.
- **`break`.** O `LOOP_EXITS` guarda a saída do laço mais interno.

No MEPA oficial, a versão correta imprime `1 2 3 4 5` (versão 3 da tabela acima e `saidas/terminal.txt`).

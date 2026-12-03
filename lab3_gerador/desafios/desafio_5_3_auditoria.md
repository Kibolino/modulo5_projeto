# Desafio 5.3: auditoria de um gerador de IA

O trecho auditado é o que um modelo de linguagem propôs na Seção 7.3 do roteiro:

```python
def emit_marked(op):
    CODE.append({'op': op, 'arg': None})
    return len(CODE)            # (A)

def patch(idx, label):
    CODE[idx]['arg'] = label    # (B)
```

Evidência executável (a partir de `lab3_gerador/`):

```bash
python3 desafios/auditoria_backpatch.py     # o trecho plugado no nosso gerador + MEPA
python3 testes_integracao.py                # Parte 5: as mesmas verificações, automatizadas
```

O script troca **só essas duas funções** no nosso gerador e compila `exemplos/dois_breaks.uc`. É um laço `while (true)` com **dois** `break`. As três pendências do laço (o `DSVF` da condição e os dois `DSVS`) vão para a mesma lista `exits`.

## 1. O índice devolvido em (A) aponta para a instrução correta?

**Não.** Depois do `append`, a instrução recém-emitida é a **última** da lista. Como os índices em Python começam em zero, ela está em `len(CODE) - 1`. `len(CODE)` aponta para a posição **seguinte**, onde ainda não há nada no momento do `return`. Quando o `backpatch` acontece, essa posição já foi ocupada pela próxima instrução, e é **ela** que recebe o rótulo.

O que o trecho da IA gerou para `dois_breaks.uc`:

```
 7 | L1: CRCT 1
 8 |     DSVF None           <- o desvio da condição ficou sem destino
 9 |     CRVL L4  ; k        <- o rótulo de saída caiu aqui (era CRVL 0,0)
   ...
16 |     DSVF None           <- o DSVF do 1º if ficou sem destino
17 |     DSVS L2  ; break    <- e o remendo dele caiu no break:
18 | L2: CRVL L4  ; k           o break agora salta para o próximo comando
   ...                          (não sai mais do laço)
21 |     DSVF None
22 |     DSVS L3  ; break    <- idem para o 2º break
23 | L3: CRVL L4  ; k
```

São três estragos ao mesmo tempo:

- três desvios sem destino;
- três instruções com o argumento sobrescrito (`CRVL 0,0` virou `CRVL L4`);
- os dois `break` **redirecionados** para o fim do `if`, ou seja, transformados em comandos vazios.

## 2. Se a lista contiver um índice já remendado, o que acontece? Como proteger?

O (B) sobrescreve **sem aviso**. O desvio troca de destino, e o programa salta para o lugar errado. No script, um `DSVS` remendado para `L1` e remendado de novo vai para `L9`.

A proteção está no `patch` de `lab3_gerador.py`, que confere duas coisas antes de escrever:

1. **a instrução na posição `idx` é um desvio (`DSVS`/`DSVF`).** Isso pega o erro de (A) na hora: `erro interno: backpatch na instrução 9 (CRVL 0,0), que não é desvio`;
2. **o desvio ainda não tem destino, ou já tem o mesmo.** Um remendo com **outro** rótulo é recusado: `erro interno: instrução 0 já remendada com L1; recusando sobrescrever com L9`.

Há ainda duas redes de segurança depois do `patch`:

- **`render(strict=True)`** recusa um desvio que tenha ficado sem destino (`desvio DSVF sem destino na instrução N (faltou backpatch)`);
- **o verificador de pilha (seção 7)** recusa caminhos que cheguem a um rótulo com alturas diferentes.

## 3. A correção, provada com dois `break`

```python
def _append(op, arg, comment=None):
    CODE.append({'label': _pending_label, 'op': op, 'arg': arg, 'comment': comment})
    ...
    return len(CODE) - 1          # índice da instrução que acabou de entrar

def emit_marked(op, comment=None):
    return _append(op, None, comment)
```

O código corrigido para `dois_breaks.uc`:

```
 8 |     DSVF L4             <- condição do laço
17 |     DSVS L4  ; break    <- 1º break
22 |     DSVS L4  ; break    <- 2º break
25 |     DSVS L1
26 | L4: CRVL 0,0  ; k       <- saída do laço: backpatch(exits, L4) remendou os três
```

Os dois `break` são remendados para `L4`, a saída do laço, e cada um é exercitado por uma entrada:

| entrada | qual `break` sai | MEPA | esperado |
|---|---|---|---|
| `3` | o 1º (`k == limite`) | `1 2 300` | `1 2 300` |
| `9` | o 2º (`k >= 5`) | `1 2 3 4 500` | `1 2 3 4 500` |

## 4. Por que o bug é silencioso e só a execução o revela

O erro de (A) é um *off-by-one* que **nunca produz um índice inválido**. `len(CODE)` aponta para a instrução seguinte, que existe quando o remendo acontece, então o Python não levanta `IndexError`. E (B) escreve num dicionário, operação que nunca falha. Nada no gerador sabe que o argumento de um `CRVL` (`0,0`) e o de um `DSVF` (um rótulo) são coisas diferentes, então o rótulo é aceito em qualquer instrução.

O compilador termina normalmente e gera um texto com cara de código MEPA, com todos os rótulos presentes. **Só ao carregar e executar** no MEPA aparece o problema. Aqui foi `Argumentos inválidos para instrução 9`, porque `CRVL` exige dois argumentos. Mas o carregador do MEPA (`fixArgs`) troca **qualquer** nome de rótulo pelo endereço dele, em **qualquer** instrução: se a instrução seguinte fosse um `CRCT` ou um `AMEM`, `CRCT L4` seria aceito como "carregue a constante 26", e o programa rodaria calculando valores errados, sem mensagem nenhuma.

Por isso as proteções ficam **no gerador**, onde a intenção é conhecida: o `patch` sabe que só desvios podem ser remendados, e o `render` sabe que todo desvio precisa de destino.

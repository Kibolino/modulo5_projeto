// break de dentro de um bloco com declaracao: o DMEM antes do DSVS devolve
// a memoria do bloco. Sem ele, cada volta do laco externo deixaria 4
// posicoes presas, e 300 voltas estourariam a pilha do MEPA.
// espera: aceito
// contem: DMEM 4	; break
// execucao: -> 300
{ int i; int s; i = 0; s = 0;
  while (i < 300) {
    while (true) { int t; t = 1; s = s + t; break; }
    i = i + 1;
  }
  print(s); }

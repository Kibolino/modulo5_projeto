// Bloco com declaracao dentro do laco: AMEM e DMEM a cada volta, a pilha
// nao cresce (300 voltas cabem nas 500 posicoes do MEPA).
// espera: aceito
// execucao: -> 300
{ int i; int s; i = 0; s = 0;
  while (i < 300) { int t; t = 1; s = s + t; i = i + 1; }
  print(s); }

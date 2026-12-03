// Secao 4.4 e Desafio 5.3: DOIS break no mesmo laco; os dois vao para a mesma
// lista exits e sao remendados pelo mesmo backpatch.
// espera: aceito
// execucao: 3 -> 1 2 300
// execucao: 9 -> 1 2 3 4 500
{ int k; int limite;
  read(limite);
  k = 0;
  while (true) {
    k = k + 1;
    if (k == limite) break;
    if (k >= 5) break;
    print(k);
  }
  print(k * 100); }

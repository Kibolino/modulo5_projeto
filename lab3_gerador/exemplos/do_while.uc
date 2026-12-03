// Secao 4.3: o corpo executa ao menos uma vez, mesmo com a condicao falsa.
// espera: aceito
// execucao: -> 10 3
{ int i; i = 10;
  do { print(i); i = i + 1; } while (i < 3);
  i = 0;
  do i = i + 1; while (i < 3);
  print(i); }

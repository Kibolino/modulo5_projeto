// Backpatch: if/else encadeados e um laço com DUAS saídas por break.
// Lê números até encontrar 0 (no máximo 10) e conta quantos são
// negativos, pequenos (1 a 9) e grandes (10 ou mais).
// entrada: 4 -2 15 7 0
// saida: 1 2 1
{
  int x; int neg; int peq; int gde; int lidos;
  neg = 0; peq = 0; gde = 0; lidos = 0;
  while (true) {
    if (lidos == 10) break;
    read(x);
    lidos = lidos + 1;
    if (x == 0) break;
    else if (x < 0) neg = neg + 1;
    else if (x < 10) peq = peq + 1;
    else gde = gde + 1;
  }
  print(neg); print(peq); print(gde);
}

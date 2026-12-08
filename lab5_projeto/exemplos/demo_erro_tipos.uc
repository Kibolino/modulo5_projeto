// Erro semântico: um bool não pode ser guardado num int.
// O compilador recusa o programa na linha 7, na fase semântica.
{
  int total; bool pronto;
  total = 10;
  pronto = total > 5;
  total = pronto;
  print(total);
}

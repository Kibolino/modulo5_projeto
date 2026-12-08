// Erro sintático: falta o ';' no fim da linha 5. O parser só percebe
// o erro no token seguinte, 'print', na linha 6: é essa linha que ele cita.
{
  int a;
  a = 2 * 3
  print(a);
}

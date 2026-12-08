// Escopos, sombreamento, blocos irmãos, registro, ponteiro e char.
// saida: 2 11 2 25 66
{
  int x; char c;
  record { int dia; int mes; } data;
  int # p;
  x = 1;
  c = 'A';
  data.dia = 25; data.mes = 12;
  { int x;                 // este x sombreia o x de fora
    x = 2;
    print(x); }            // 2
  { int y;                 // bloco irmão: a pilha ganha um AMEM de folga
    y = x + 10;
    print(y); }            // 11: o x de fora vale 1
  p = &x;
  print(#p + 1);           // 2: lê x através do ponteiro
  #p = data.dia;           // grava em x através do ponteiro
  print(x);                // 25
  print(c + 1);            // 66: char é numérico ('A' = 65)
}

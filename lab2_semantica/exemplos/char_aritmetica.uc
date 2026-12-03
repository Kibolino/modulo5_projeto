// Desafio 6.1, item 3: c + 1 resulta em int (max_type(Char, Int) = Int);
// c + 'b' continua char (max_type(Char, Char) = Char).
// espera: aceito
// rastro: + (char, int) -> int
// rastro: + (char, char) -> char
// saida: 98 195
{ char c; int x; char d;
  c = 'a';
  x = c + 1; print(x);
  d = c + 'b'; print(d); }

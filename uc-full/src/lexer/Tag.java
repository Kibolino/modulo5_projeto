package lexer;

/**
 * Códigos das tags usadas pelo {@link Lexer} e pelo {@link parser.Parser}.
 * 
 * <p>
 * Cada constante representa uma categoria léxica. Tags com valor menor que 256
 * são tratadas como caracteres simples (por exemplo, '{', '+', ';'). Tags
 * acima de 255 são definidas aqui.
 * </p>
 * 
 * <table border="1" style="border-collapse: collapse;">
 * <caption>Tags léxicas da linguagem μC</caption>
 * <tr>
 * <th>Tag</th>
 * <th>Valor</th>
 * <th>Significado</th>
 * </tr>
 * <tr><td>AND</td><td>256</td><td>operador {@code &&}</td></tr>
 * <tr><td>BASIC</td><td>257</td><td>tipo básico ({@code int}, {@code float}, etc.)</td></tr>
 * <tr><td>BREAK</td><td>258</td><td>comando {@code break}</td></tr>
 * <tr><td>DO</td><td>259</td><td>comando {@code do}</td></tr>
 * <tr><td>ELSE</td><td>260</td><td>comando {@code else}</td></tr>
 * <tr><td>EQ</td><td>261</td><td>operador {@code ==}</td></tr>
 * <tr><td>FALSE</td><td>262</td><td>literal {@code false}</td></tr>
 * <tr><td>GE</td><td>263</td><td>operador {@code >=}</td></tr>
 * <tr><td>ID</td><td>264</td><td>identificador</td></tr>
 * <tr><td>IF</td><td>265</td><td>comando {@code if}</td></tr>
 * <tr><td>INDEX</td><td>266</td><td>tipo arranjo ({@code [size] of T})</td></tr>
 * <tr><td>LE</td><td>267</td><td>operador {@code <=}</td></tr>
 * <tr><td>NE</td><td>269</td><td>operador {@code !=}</td></tr>
 * <tr><td>NUM</td><td>270</td><td>literal inteiro</td></tr>
 * <tr><td>OR</td><td>271</td><td>operador {@code ||}</td></tr>
 * <tr><td>PRINT</td><td>272</td><td>comando {@code print}</td></tr>
 * <tr><td>READ</td><td>273</td><td>comando {@code read}</td></tr>
 * <tr><td>REAL</td><td>274</td><td>literal real</td></tr>
 * <tr><td>TRUE</td><td>276</td><td>literal {@code true}</td></tr>
 * <tr><td>WHILE</td><td>277</td><td>comando {@code while}</td></tr>
 * <tr><td>POINTER</td><td>278</td><td>tipo ponteiro ({@code T#})</td></tr>
 * <tr><td>RECORD</td><td>279</td><td>tipo registro ({@code record})</td></tr>
 * <tr><td>EOF</td><td>280</td><td>fim de arquivo</td></tr>
 * </table>
 * 
 * @author Walter Aoiama Nagai
 */
public class Tag {
	/**
	 * Classe de constantes — não deve ser instanciada.
	 */
	private Tag() {
	}

	/** Operador lógico {@code &&}. */
	public final static int AND = 256;
	/** Tipo básico ({@code int}, {@code float}, {@code char}, {@code bool}). */
	public final static int BASIC = 257;
	/** Comando {@code break}. */
	public final static int BREAK = 258;
	/** Comando {@code do}. */
	public final static int DO = 259;
	/** Comando {@code else}. */
	public final static int ELSE = 260;
	/** Operador relacional {@code ==}. */
	public final static int EQ = 261;
	/** Literal booleano {@code false}. */
	public final static int FALSE = 262;
	/** Operador relacional {@code >=}. */
	public final static int GE = 263;
	/** Identificador de variável. */
	public final static int ID = 264;
	/** Comando {@code if}. */
	public final static int IF = 265;
	/** Tipo arranjo ({@code [size] of T}). */
	public final static int INDEX = 266;
	/** Operador relacional {@code <=}. */
	public final static int LE = 267;
	/** Operador relacional {@code !=}. */
	public final static int NE = 269;
	/** Literal inteiro. */
	public final static int NUM = 270;
	/** Operador lógico {@code ||}. */
	public final static int OR = 271;
	/** Comando {@code print}. */
	public final static int PRINT = 272;
	/** Comando {@code read}. */
	public final static int READ = 273;
	/** Literal real. */
	public final static int REAL = 274;
	/** Literal booleano {@code true}. */
	public final static int TRUE = 276;
	/** Comando {@code while}. */
	public final static int WHILE = 277;
	/** Tipo ponteiro ({@code T#}). */
	public final static int POINTER = 278;
	/** Tipo registro ({@code record}). */
	public final static int RECORD = 279;
	/** Fim de arquivo. */
	public final static int EOF = 280;
}

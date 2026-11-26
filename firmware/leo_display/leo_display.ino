#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <Adafruit_ST7735.h>

#define TFT_CS 27
#define TFT_RST 25
#define TFT_DC 26
#define TFT_MOSI 23
#define TFT_SCLK 18
Adafruit_ST7735 tft(TFT_CS, TFT_DC, TFT_MOSI, TFT_SCLK, TFT_RST);
Adafruit_SSD1306 oled(128, 64, &Wire, -1);

enum Estado { NEUTRO, OUVINDO, PENSANDO, FALANDO, DORMINDO, FELIZ, CONFUSO };
const int OLHO_E = 39;
const int OLHO_D = 89;

int olhar = 0;
unsigned long proxOlhar = 0;

unsigned long ultimaAtividade = 0;
unsigned long fimExpressao = 0;

const unsigned long TEMPO_SONO = 10000; // 10 segundos para teste
const unsigned long DURACAO_EXPRESSAO = 3000;
Estado estado = NEUTRO;
Estado estadoDepois = NEUTRO;

// Tela de repouso
String repData = "", repHora = "", repTemp = "";
bool temRepouso = false;
bool mostrandoRepouso = false;
unsigned long ultimaTelaTexto = 0;
const unsigned long ESPERA_REPOUSO = 30000;

unsigned long tFrame = 0, proxPisca = 0, fimPisca = 0;
bool piscando = false;
String linha = "";

void olhoFeliz(int cx) {
  oled.drawCircle(cx, 34, 10, SSD1306_WHITE);
  oled.fillRect(cx - 11, 24, 22, 12, SSD1306_BLACK);
  oled.drawLine(cx - 10, 34, cx, 25, SSD1306_WHITE);
  oled.drawLine(cx, 25, cx + 10, 34, SSD1306_WHITE);
}

void desenhaZ() {
  oled.setTextSize(1);
  oled.setTextColor(SSD1306_WHITE);
  oled.setCursor(104, 8);
  oled.print("z");
  oled.setCursor(112, 2);
  oled.print("z");
}

void desenhaRosto() {
  oled.clearDisplay();

  if (estado == DORMINDO) {
    oled.drawLine(OLHO_E - 10, 34, OLHO_E + 10, 34, SSD1306_WHITE);
    oled.drawLine(OLHO_D - 10, 34, OLHO_D + 10, 34, SSD1306_WHITE);
    desenhaZ();
  }
  else if (estado == FELIZ) {
    olhoFeliz(OLHO_E);
    olhoFeliz(OLHO_D);

    oled.drawLine(48, 52, 54, 57, SSD1306_WHITE);
    oled.drawLine(54, 57, 64, 60, SSD1306_WHITE);
    oled.drawLine(64, 60, 74, 57, SSD1306_WHITE);
    oled.drawLine(74, 57, 80, 52, SSD1306_WHITE);
  }
  else if (estado == CONFUSO) {
    oled.drawCircle(OLHO_E, 34, 10, SSD1306_WHITE);
    oled.fillCircle(OLHO_E, 34, 4, SSD1306_WHITE);

    oled.drawCircle(OLHO_D, 34, 7, SSD1306_WHITE);
    oled.fillCircle(OLHO_D, 34, 3, SSD1306_WHITE);

    oled.setTextSize(2);
    oled.setCursor(58, 48);
    oled.print("?");
  }
  else {
    int deslocamento = (estado == NEUTRO) ? olhar : 0;

    if (piscando) {
      oled.drawLine(OLHO_E - 10, 34, OLHO_E + 10, 34, SSD1306_WHITE);
      oled.drawLine(OLHO_D - 10, 34, OLHO_D + 10, 34, SSD1306_WHITE);
    }
    else {
      int altura = (estado == OUVINDO) ? 15 : 10;

      oled.fillRoundRect(
        OLHO_E - 10 + deslocamento, 34 - altura,
        20, altura * 2, 8, SSD1306_WHITE
      );

      oled.fillRoundRect(
        OLHO_D - 10 + deslocamento, 34 - altura,
        20, altura * 2, 8, SSD1306_WHITE
      );
    }

    if (estado == FALANDO) {
      oled.fillRoundRect(57, 49, 14, 13, 6, SSD1306_WHITE);
    }
  }

  oled.display();
}

void atualizaPisca() {
  unsigned long agora = millis();
  if (!piscando && agora >= proxPisca) {
    piscando = true;
    fimPisca = agora + 120;
  } else if (piscando && agora >= fimPisca) {
    piscando = false;
    proxPisca = agora + random(1500, 4000);
  }
}

void atualizaOlhar() {
  if (estado != NEUTRO) return;

  if (millis() >= proxOlhar) {
    int opcoes[] = {-10, 0, 10};
    olhar = opcoes[random(0, 3)];

    proxOlhar = millis() + random(2500, 6001);
    desenhaRosto();
  }
}

void atualizaEstado() {
  unsigned long agora = millis();
  
  if ((estado == FELIZ || estado == CONFUSO) && agora >= fimExpressao) {
    estado = estadoDepois;
    estadoDepois = NEUTRO;
    ultimaAtividade = agora;
  }

  if (estado == NEUTRO && agora - ultimaAtividade >= TEMPO_SONO) {
    estado = DORMINDO;
    desenhaRosto();
  }
}

const int MAX_COLUNAS = 25;
const int LINHAS_POR_PAGINA = 9;
const int MAX_LINHAS = 64;

String tituloAtual = "";
String textoAtual = "";
String linhasTela[MAX_LINHAS];

int totalLinhas = 0;
int paginaAtual = 0;
int totalPaginas = 1;

unsigned long ultimaPagina = 0;
const unsigned long INTERVALO_PAGINA = 3500;

void adicionaLinha(String texto) {
  if (totalLinhas < MAX_LINHAS) {
    linhasTela[totalLinhas++] = texto;
  }
}

void montaLinhas() {
  totalLinhas = 0;

  String restante = textoAtual;
  restante.trim();

  while (restante.length() > 0 && totalLinhas < MAX_LINHAS) {
    if (restante.length() <= MAX_COLUNAS) {
      adicionaLinha(restante);
      break;
    }

    int corte = restante.lastIndexOf(' ', MAX_COLUNAS);

    if (corte <= 0) {
      corte = MAX_COLUNAS;
    }

    adicionaLinha(restante.substring(0, corte));

    restante = restante.substring(corte);
    restante.trim();
  }

  if (totalLinhas == 0) {
    adicionaLinha("");
  }

  totalPaginas = (totalLinhas + LINHAS_POR_PAGINA - 1)
                 / LINHAS_POR_PAGINA;
}

void desenhaWifi(uint16_t cor) {
  tft.drawLine(136, 5, 140, 2, cor);
  tft.drawLine(140, 2, 145, 1, cor);
  tft.drawLine(145, 1, 150, 2, cor);
  tft.drawLine(150, 2, 154, 5, cor);

  tft.drawLine(140, 8, 142, 6, cor);
  tft.drawLine(142, 6, 145, 5, cor);
  tft.drawLine(145, 5, 148, 6, cor);
  tft.drawLine(148, 6, 150, 8, cor);

  tft.fillCircle(145, 11, 1, cor);
}

void desenhaPagina() {
  const uint16_t AMBAR = tft.color565(255, 170, 0);
  const uint16_t SOLAR = tft.color565(255, 210, 0);

  tft.fillScreen(ST77XX_BLACK);
  tft.setTextWrap(false);
  tft.setTextSize(1);

  tft.setTextColor(SOLAR);
  tft.setCursor(4, 4);
  tft.print("L.E.O.");

  desenhaWifi(SOLAR);

  tft.drawFastHLine(4, 16, 152, AMBAR);

  tft.setTextColor(ST77XX_WHITE);
  int inicio = paginaAtual * LINHAS_POR_PAGINA;

  for (int i = 0; i < LINHAS_POR_PAGINA; i++) {
    int indice = inicio + i;
    if (indice >= totalLinhas) break;

    tft.setCursor(4, 22 + (i * 10));
    tft.print(linhasTela[indice]);
  }

  tft.drawFastHLine(4, 114, 152, AMBAR);
  tft.setTextColor(SOLAR);
  tft.setCursor(120, 117);
  tft.print(paginaAtual + 1);
  tft.print("/");
  tft.print(totalPaginas);
}
void mostraTela(String titulo, String texto) {
  mostrandoRepouso = false;
  ultimaTelaTexto = millis();
  tituloAtual = titulo;
  textoAtual = texto;

  montaLinhas();

  paginaAtual = 0;
  ultimaPagina = millis();

  desenhaPagina();
}

void atualizaPaginacao() {
  if (mostrandoRepouso || totalPaginas <= 1) return;

  if (millis() - ultimaPagina >= INTERVALO_PAGINA) {
    ultimaPagina = millis();

    paginaAtual++;

    if (paginaAtual >= totalPaginas) {
      paginaAtual = 0;
    }

    desenhaPagina();
  }
}

int xCentro(int colunas, int tamanho) {
  int x = (160 - colunas * 6 * tamanho) / 2;
  return x < 0 ? 0 : x;
}

void desenhaRepouso() {
  const uint16_t AMBAR = tft.color565(255, 170, 0);
  const uint16_t SOLAR = tft.color565(255, 210, 0);

  mostrandoRepouso = true;
  tft.fillScreen(ST77XX_BLACK);
  tft.setTextWrap(false);

  tft.setTextSize(1);
  tft.setTextColor(SOLAR);
  tft.setCursor(4, 4);
  tft.print("L.E.O.");

  desenhaWifi(SOLAR);

  tft.drawFastHLine(4, 16, 152, AMBAR);

  tft.setTextColor(SOLAR);
  tft.setTextSize(4);
  tft.setCursor(xCentro(repHora.length(), 4), 28);
  tft.print(repHora);

  tft.setTextColor(ST77XX_WHITE);
  tft.setTextSize(2);
  tft.setCursor(xCentro(repData.length(), 2), 72);
  tft.print(repData);

  if (repTemp.length() > 0) {
    tft.setTextColor(AMBAR);
    tft.setCursor(xCentro(repTemp.length() + 2, 2), 99);
    tft.print(repTemp);
    tft.write(247);
    tft.print("C");
  }

  tft.drawFastHLine(4, 119, 152, AMBAR);
}
void atualizaRepouso() {
  bool deveMostrar = temRepouso &&
                     (estado == NEUTRO || estado == DORMINDO) &&
                     millis() - ultimaTelaTexto >= ESPERA_REPOUSO;

  if (deveMostrar && !mostrandoRepouso) {
    desenhaRepouso();
  }
}


void processa(String cmd) {
  cmd.trim();

    if (cmd.startsWith("E:")) {
    String e = cmd.substring(2);
    e.trim();
    e.toLowerCase();

    Estado novo = estado;
    bool comandoValido = true;

    if (e == "neutro") novo = NEUTRO;
    else if (e == "ouvindo") novo = OUVINDO;
    else if (e == "pensando") novo = PENSANDO;
    else if (e == "falando") novo = FALANDO;
    else if (e == "dormindo") novo = DORMINDO;
    else if (e == "feliz") novo = FELIZ;
    else if (e == "confuso") novo = CONFUSO;
    else comandoValido = false;

    if (!comandoValido) {
      Serial.println("ERRO");
      return;
    }

    bool expressaoAtiva = (estado == FELIZ || estado == CONFUSO)
                          && millis() < fimExpressao;

    if (expressaoAtiva && (novo == OUVINDO || novo == NEUTRO)) {
      estadoDepois = novo;
    } else {
      estado = novo;
      estadoDepois = NEUTRO;

      if (novo == FELIZ || novo == CONFUSO) {
        fimExpressao = millis() + DURACAO_EXPRESSAO;
      }
    }

    ultimaAtividade = millis();
    Serial.println("OK");
  } else if (cmd.startsWith("T:")) {
    String resto = cmd.substring(2);
    int sep = resto.indexOf('|');

    String titulo = sep >= 0 ? resto.substring(0, sep) : "";
    String texto = sep >= 0 ? resto.substring(sep + 1) : resto;

    mostraTela(titulo, texto);
    ultimaAtividade = millis();
    Serial.println("OK");

  } else if (cmd.startsWith("R:")) {
    String resto = cmd.substring(2);

    int s1 = resto.indexOf('|');
    int s2 = resto.indexOf('|', s1 + 1);

    if (s1 < 0 || s2 < 0) {
      Serial.println("ERRO");
      return;
    }

    repData = resto.substring(0, s1);
    repHora = resto.substring(s1 + 1, s2);
    repTemp = resto.substring(s2 + 1);

    temRepouso = true;

    if (mostrandoRepouso) desenhaRepouso();

    Serial.println("OK");
  }
}

void setup() {
  Serial.begin(115200);
  tft.initR(INITR_BLACKTAB);
  tft.setRotation(1);
  tft.fillScreen(ST77XX_BLACK);
  Wire.begin(21, 22);
  oled.begin(SSD1306_SWITCHCAPVCC, 0x3C);
  mostraTela("Sistema", "Assistente pronto");
}

void loop() {
  while (Serial.available()) {
    char c = Serial.read();

    if (c == '\n') {
      processa(linha);
      linha = "";
    }
    else if (c != '\r') {
      linha += c;
    }
  }

  atualizaPisca();

  atualizaOlhar();
  
  atualizaEstado();

  atualizaPaginacao();
  
  atualizaRepouso();

  if (millis() - tFrame >= 40) {
    tFrame = millis();
    desenhaRosto();
  }
}

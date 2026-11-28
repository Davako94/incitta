# InCittà Fase 2C — rapporto tecnico

Data di acquisizione: 2026-11-28. Root: `D:\inCittà\files`.

## Fonti e provenienza

- [Elenco ufficiale ISTAT dei comuni, province/UTS e regioni](https://www.istat.it/classificazione/codici-dei-comuni-delle-province-e-delle-regioni/) (file [Elenco-comuni-italiani.xlsx](https://www.istat.it/storage/codici-unita-amministrative/Elenco-comuni-italiani.xlsx)), aggiornato al 21 febbraio 2026. Acquisito il 28 novembre 2026. SHA-256: `83842076860450f7e482daecea6b7a769f5f93d0bf5b0d48802b44896d7a26d5`. Licenza CC BY 4.0 secondo le [Note legali ISTAT](https://www.istat.it/note-legali/); attribuire la fonte, collegare la licenza e indicare le modifiche.
- Il file contiene denominazione italiana, codice ISTAT alfanumerico, codice numerico, codice regione e codice/denominazione dell’unità territoriale sovracomunale. La verifica del file ha rilevato 7.894 righe comunali e 7.894 codici alfanumerici distinti.
- Fonte geografica puntuale individuata: [Località puntuali ISTAT 2021](https://www.istat.it/notizia/basi-territoriali-e-variabili-censuarie/) (shapefile indicato nella pagina). Il download non è riuscito: il server ISTAT è andato in timeout sia con richiesta HTTPS diretta sia con curl. Quindi non viene dichiarato alcun punto centroide/centro abitato verificato.
- Fonte confini amministrativi individuata: [Confini ISTAT a fini statistici al 1 gennaio 2026](https://www.istat.it/notizia/confini-delle-unita-amministrative-a-fini-statistici-al-1-gennaio-2018-2/), WGS84; la stessa pagina avverte che i confini possono essere revisionati. Non scaricata perché la fonte puntuale dei centri non è stata acquisita e non sono stati calcolati centroidi sostitutivi.

## Esito sui 136 comuni attivi

- 136/136 corrispondenze univoche in provincia (codice UTS `012`, Varese), regione (codice `03`, Lombardia) e denominazione normalizzata; i nomi sono presenti nell’elenco ufficiale aggiornato al 21 febbraio 2026. Nessuna omonimia/ambiguità residua nel sottoinsieme della provincia.
- I 136 slug sono rimasti invariati e ciascun record è collegato al registry tramite codice ISTAT alfanumerico.
- L’elenco ISTAT contiene 136 comuni della provincia di Varese; coincide con i 136 configurati in InCittà.
- Coordinate pregresse in `comuni.json`: 134 record condividono `45.8, 8.7`, Lonate Ceppino ha `45.7, 8.867`, Tradate `45.711, 8.909`. Le coordinate sono palesemente generiche per la quasi totalità e non sono state sostituite senza fonte verificabile. I campi canonici `latitude`/`longitude` rimangono null, coordinate source/method null e stato esplicito di verifica pendente. Le chiavi legacy `lat`/`lon` restano immutate per compatibilità con `meteo.py`.
- La colonna `valid_from` è null: il file corrente certifica la fotografia dell’elenco, ma non una data iniziale comune di validità per tutti i codici. Lo snapshot è datato tramite `reference_date` e `acquired_at`.
- `previous_istat_code` è null per i record correnti; nessuna corrispondenza storica specifica viene inferita.

## Tabella dei 136 comuni

| Nome in InCittà | Slug conservato | Codice ISTAT | Provincia (codice) | Regione (codice) | Coordinate legacy lat, lon | Esito e stato coordinate |
|---|---|---:|---|---|---|---|
| Lonate Ceppino | `lonate-ceppino` | `012089` | Varese (`012`) | Lombardia (`03`) | `45.7, 8.867` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Tradate | `tradate` | `012127` | Varese (`012`) | Lombardia (`03`) | `45.711, 8.909` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Agra | `agra` | `012001` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Albizzate | `albizzate` | `012002` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Angera | `angera` | `012003` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Arcisate | `arcisate` | `012004` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Arsago Seprio | `arsago-seprio` | `012005` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Azzate | `azzate` | `012006` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Azzio | `azzio` | `012007` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Barasso | `barasso` | `012008` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Bardello con Malgesso e Bregano | `bardello-con-malgesso-e-bregano` | `012144` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Bedero Valcuvia | `bedero-valcuvia` | `012010` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Besano | `besano` | `012011` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Besnate | `besnate` | `012012` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Besozzo | `besozzo` | `012013` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Biandronno | `biandronno` | `012014` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Bisuschio | `bisuschio` | `012015` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Bodio Lomnago | `bodio-lomnago` | `012016` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Brebbia | `brebbia` | `012017` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Brenta | `brenta` | `012019` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Brezzo di Bedero | `brezzo-di-bedero` | `012020` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Brinzio | `brinzio` | `012021` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Brissago Valtravaglia | `brissago-valtravaglia` | `012022` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Brunello | `brunello` | `012023` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Brusimpiano | `brusimpiano` | `012024` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Buguggiate | `buguggiate` | `012025` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Busto Arsizio | `busto-arsizio` | `012026` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Cadegliano Viconago | `cadegliano-viconago` | `012027` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Cadrezzate con Osmate | `cadrezzate-con-osmate` | `012143` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Cairate | `cairate` | `012029` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Cantello | `cantello` | `012030` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Caravate | `caravate` | `012031` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Cardano al Campo | `cardano-al-campo` | `012032` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Carnago | `carnago` | `012033` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Caronno Pertusella | `caronno-pertusella` | `012034` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Caronno Varesino | `caronno-varesino` | `012035` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Casale Litta | `casale-litta` | `012036` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Casalzuigno | `casalzuigno` | `012037` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Casciago | `casciago` | `012038` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Casorate Sempione | `casorate-sempione` | `012039` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Cassano Magnago | `cassano-magnago` | `012040` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Cassano Valcuvia | `cassano-valcuvia` | `012041` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Castellanza | `castellanza` | `012042` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Castello Cabiaglio | `castello-cabiaglio` | `012043` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Castelseprio | `castelseprio` | `012044` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Castelveccana | `castelveccana` | `012045` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Castiglione Olona | `castiglione-olona` | `012046` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Castronno | `castronno` | `012047` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Cavaria con Premezzo | `cavaria-con-premezzo` | `012048` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Cazzago Brabbia | `cazzago-brabbia` | `012049` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Cislago | `cislago` | `012050` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Cittiglio | `cittiglio` | `012051` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Clivio | `clivio` | `012052` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Cocquio Trevisago | `cocquio-trevisago` | `012053` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Comabbio | `comabbio` | `012054` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Comerio | `comerio` | `012055` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Cremenaga | `cremenaga` | `012056` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Crosio della Valle | `crosio-della-valle` | `012057` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Cuasso al Monte | `cuasso-al-monte` | `012058` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Cugliate Fabiasco | `cugliate-fabiasco` | `012059` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Cunardo | `cunardo` | `012060` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Curiglia con Monteviasco | `curiglia-con-monteviasco` | `012061` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Cuveglio | `cuveglio` | `012062` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Cuvio | `cuvio` | `012063` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Daverio | `daverio` | `012064` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Dumenza | `dumenza` | `012065` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Duno | `duno` | `012066` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Fagnano Olona | `fagnano-olona` | `012067` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Ferno | `ferno` | `012068` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Ferrera di Varese | `ferrera-di-varese` | `012069` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Gallarate | `gallarate` | `012070` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Galliate Lombardo | `galliate-lombardo` | `012071` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Gavirate | `gavirate` | `012072` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Gazzada Schianno | `gazzada-schianno` | `012073` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Gemonio | `gemonio` | `012074` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Gerenzano | `gerenzano` | `012075` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Germignaga | `germignaga` | `012076` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Golasecca | `golasecca` | `012077` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Gorla Maggiore | `gorla-maggiore` | `012078` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Gorla Minore | `gorla-minore` | `012079` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Gornate Olona | `gornate-olona` | `012080` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Grantola | `grantola` | `012081` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Inarzo | `inarzo` | `012082` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Induno Olona | `induno-olona` | `012083` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Ispra | `ispra` | `012084` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Jerago con Orago | `jerago-con-orago` | `012085` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Lavena Ponte Tresa | `lavena-ponte-tresa` | `012086` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Laveno Mombello | `laveno-mombello` | `012087` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Leggiuno | `leggiuno` | `012088` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Lonate Pozzolo | `lonate-pozzolo` | `012090` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Lozza | `lozza` | `012091` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Luino | `luino` | `012092` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Luvinate | `luvinate` | `012093` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Maccagno con Pino e Veddasca | `maccagno-con-pino-e-veddasca` | `012142` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Malnate | `malnate` | `012096` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Marchirolo | `marchirolo` | `012097` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Marnate | `marnate` | `012098` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Marzio | `marzio` | `012099` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Masciago Primo | `masciago-primo` | `012100` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Mercallo | `mercallo` | `012101` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Mesenzana | `mesenzana` | `012102` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Montegrino Valtravaglia | `montegrino-valtravaglia` | `012103` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Monvalle | `monvalle` | `012104` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Morazzone | `morazzone` | `012105` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Mornago | `mornago` | `012106` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Oggiona con Santo Stefano | `oggiona-con-santo-stefano` | `012107` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Olgiate Olona | `olgiate-olona` | `012108` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Origgio | `origgio` | `012109` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Orino | `orino` | `012110` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Porto Ceresio | `porto-ceresio` | `012113` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Porto Valtravaglia | `porto-valtravaglia` | `012114` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Rancio Valcuvia | `rancio-valcuvia` | `012115` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Ranco | `ranco` | `012116` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Saltrio | `saltrio` | `012117` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Samarate | `samarate` | `012118` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Sangiano | `sangiano` | `012141` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Saronno | `saronno` | `012119` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Sesto Calende | `sesto-calende` | `012120` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Solbiate Arno | `solbiate-arno` | `012121` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Solbiate Olona | `solbiate-olona` | `012122` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Somma Lombardo | `somma-lombardo` | `012123` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Sumirago | `sumirago` | `012124` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Taino | `taino` | `012125` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Ternate | `ternate` | `012126` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Travedona Monate | `travedona-monate` | `012128` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Tronzano Lago Maggiore | `tronzano-lago-maggiore` | `012129` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Uboldo | `uboldo` | `012130` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Valganna | `valganna` | `012131` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Varano Borghi | `varano-borghi` | `012132` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Varese | `varese` | `012133` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Vedano Olona | `vedano-olona` | `012134` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Venegono Inferiore | `venegono-inferiore` | `012136` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Venegono Superiore | `venegono-superiore` | `012137` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Vergiate | `vergiate` | `012138` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Viggiu | `viggiu` | `012139` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |
| Vizzola Ticino | `vizzola-ticino` | `012140` | Varese (`012`) | Lombardia (`03`) | `45.8, 8.7` | Corrispondenza ISTAT univoca; punto legacy non verificato |

## Schema e compatibilità

- Dataset nazionale separato: `dati/territoriali/comuni-italiani.json`; 7.894 unità, chiave applicativa naturale `istat_code`; province/regioni rappresentate con codici ISTAT; `is_active_in_incitta` attiva solo gli attuali 136 record. Non vengono create pagine per gli altri comuni.
- Campi inclusi per la futura storicizzazione: `territorial_status`, `previous_istat_code`, `valid_from`, `valid_to`; le date/codici non pubblicati dalla fonte rimangono null. Il modello relazionale Supabase potrà usare `territorial_units(istat_code PRIMARY KEY, parent_istat_code REFERENCES territorial_units(istat_code), unit_type, slug UNIQUE NULLABLE, name, status, valid_from, valid_to, previous_istat_code REFERENCES territorial_units(istat_code), latitude, longitude, coordinates_source, coordinates_method, source_id)`, con tabelle distinte per le future frazioni/quartieri collegate al comune padre e tabelle di join per comuni seguiti/preferiti. Questa fase non crea servizi Supabase.
- `comuni.json` mantiene `nome`, `slug`, `lat`, `lon`, fonti, siti, rifiuti e gli altri dati esistenti; i nuovi campi sono additivi. `incitta.py` e `meteo.py` non richiedono cambi.

## Attività residue

- Acquisire nuovamente lo shapefile ISTAT 2021 e verificare per `PRO_COM`/codice comunale il punto `CENTRO_CL` (o attributo capoluogo equivalente), il sistema di riferimento, la conversione a WGS84 e l’inclusione nel poligono comunale. Aggiornare solo i record realmente verificati; se un punto non è disponibile, scegliere un metodo alternativo documentato o lasciare il campo canonico null.
- A ogni refresh nazionale, controllare variazioni ISTAT, codici soppressi/precedenti e date di validità sulla fonte storica ISTAT/SITUAS; non inferire continuità storica dai soli codici correnti.
- La licenza documentata riguarda i contenuti ISTAT secondo le Note legali generali; controllare eventuali indicazioni specifiche che accompagnino gli shapefile prima di redistribuire quei file.

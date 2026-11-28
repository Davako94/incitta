# InCittà GRUPPO: predisposizione Supabase

Questa cartella prepara uno schema iniziale per PostgreSQL/Supabase. **Non è collegata a un progetto online**: il sito statico Python continua a essere pubblico e non usa login, database, API o caricamento immagini. I dati dimostrativi già presenti in GRUPPO non sono importati come segnalazioni reali.

## Componenti

- `migrations/20261128000100_civic_group_backend.sql`: tabelle, vincoli, ruoli, RPC, RLS e bucket privato.
- `config.toml`: configurazione esclusivamente locale per Supabase CLI.
- `tests/`: prove pgTAP da eseguire su database locale usa-e-getta.
- `frontend/config.js`: segnaposto browser non incluso nelle pagine e senza credenziali.
- `../scripts/import_territorial_units_supabase.py`: import idempotente con dry run predefinito.
- `../.env.example`: nomi delle sole impostazioni pubbliche, vuote.

## Modello e relazioni

```mermaid
erDiagram
  AUTH_USERS ||--|| PROFILES : has
  AUTH_USERS ||--o{ USER_ROLES : assigned
  AUTH_USERS ||--o{ FOLLOWED_TERRITORIES : follows
  TERRITORIAL_UNITS ||--o{ FOLLOWED_TERRITORIES : followed
  TERRITORIAL_UNITS ||--o{ REPORTS : municipality
  REPORT_CATEGORIES ||--o{ REPORTS : classifies
  AUTH_USERS o|--o{ REPORTS : authors
  REPORTS ||--o{ REPORT_ATTACHMENTS : includes
  AUTH_USERS ||--o{ FAVORITES : saves
  REPORTS ||--o{ FAVORITES : saved
  REPORTS ||--o{ MODERATION_ACTIONS : audited
  AUTH_USERS o|--o{ MODERATION_ACTIONS : moderates
  AUTH_USERS ||--o| NOTIFICATION_PREFERENCES : configures
  TERRITORIAL_UNITS ||--o{ TERRITORIAL_UNITS : parent
```

| Entità | Scopo e vincoli principali |
| --- | --- |
| `territorial_units` | Regioni, province/UTS, comuni e future articolazioni locali; codice ISTAT univoco ove disponibile, gerarchia per codice, validità storica e coordinate marcate come non verificate finché non certificate. |
| `profiles`, `user_roles` | Profilo privato collegato a `auth.users`; ruolo base creato da trigger senza fidarsi dei metadati del client. |
| `followed_territories` | Relazione proprietario-comune/territorio, chiave composta e accesso limitato al proprietario. |
| `report_categories` | ID stabili iniziali allineati a `dati/gruppo/categorie.json`; modifica client disabilitata. |
| `reports` | Contenuto, comune ISTAT, categoria, autore, coordinate facoltative, stato moderazione separato da quello operativo. |
| `report_attachments` | Prenotazione e metadati file collegati al proprietario e alla segnalazione. |
| `favorites` | Relazione utente-segnalazione univoca; possibile solo per contenuti pubblicati. |
| `moderation_actions` | Registro append-only per il client con decisione, attore, stato precedente/nuovo e motivazione. |
| `notification_preferences` | Preferenze pronte per notifiche future, senza invio effettivo di notifiche. |

La chiave interna delle entità è UUID; il codice ISTAT individua il comune. Non si usa il nome come chiave. Le modifiche di ruolo, moderazione, stato operativo e importanza passano da RPC `SECURITY DEFINER` con `search_path` vuoto e controlli server-side. Un utente può leggere le proprie segnalazioni; anonimi e utenti leggono solo segnalazioni approvate non dimostrative. Le colonne personali/autore e i motivi di moderazione non sono esposti nella vista pubblica. L'ultimo amministratore non può essere rimosso tramite l'RPC.

## Avvio locale controllato

Prerequisiti: Docker Desktop e Supabase CLI già installati. Da questa root:

```powershell
cd D:\inCittà\files
supabase start
supabase test db
```

`supabase test db` opera sullo stack locale. Non usare `supabase db reset` su dati locali che vuoi conservare: il reset ricrea il database. In questa fase non sono stati avviati servizi e non è stato collegato un progetto remoto. La migrazione è solo uno schema nuovo, ma va comunque provata prima su un ambiente locale isolato e revisionata prima dell'applicazione a un database esistente.

## Ruoli e primo amministratore

Le nuove registrazioni creano esclusivamente il ruolo `user`. Solo `admin_set_user_role` permette ad un amministratore di assegnare o togliere `moderator`/`admin`; gli utenti e i moderatori non hanno grant diretti su `user_roles`. Dopo aver verificato l'account iniziale in Auth, un operatore fidato deve assegnare il primo admin dal SQL Editor del progetto (sostituire con l'UUID verificato, non con input del browser):

```sql
insert into public.user_roles(user_id, role)
values ('UUID-VERIFICATO-DA-AUTH', 'admin');
```

Questa operazione è deliberatamente manuale e non è stata eseguita. Proteggere l'accesso all'account admin con MFA e limitare gli operatori del progetto.

## Storage

Il bucket `report-images` è privato e limita i file a JPEG, PNG o WebP fino a 5 MiB. Se esiste già un bucket con questo ID, la migrazione non ne cambia le impostazioni e si interrompe se non è già privato e conforme: ispezionarlo prima di procedere. Il flusso previsto è: creare un report pending, chiedere `reserve_report_attachment`, caricare sul path restituito senza upsert, quindi chiamare `confirm_report_attachment`. I path sono `<user UUID>/<report UUID>/<attachment UUID>.<estensione>`. Solo un allegato caricato e appartenente a una segnalazione approvata è scaricabile da anonimi; la policy è operation-aware e non concede listaggio pubblico. Il proprietario e i moderatori possono leggere file privati coerenti col loro ruolo.

Il controllo MIME del browser e i metadati dello storage non sostituiscono l'ispezione del contenuto. Prima di permettere upload in produzione, aggiungere verifica reale del magic number, scansione malware e rimozione EXIF, idealmente in un servizio backend isolato. Nessuna policy concede update/delete degli oggetti dall'app. Le immagini non sono rese pubbliche finché la segnalazione non è approvata.

## Dati territoriali

`python scripts/import_territorial_units_supabase.py` è un dry run: valida il registro nazionale, 7.894 codici ISTAT unici, i 136 comuni attivi e la gerarchia attesa di 20 regioni e 110 province/UTS. Non effettua connessioni. L'opzione `--apply` richiede `SUPABASE_URL` e `SUPABASE_SERVICE_ROLE_KEY` impostate nell'ambiente server/terminale e fa upsert per codice ISTAT in ordine regione, provincia, comune. Prima legge i codici già presenti e conserva slug e comuni attivi, oltre alle coordinate già certificate nel database. Le coordinate non verificate del registro restano marcate `unverified` e nulle.

```powershell
python scripts/import_territorial_units_supabase.py
# Solo dopo aver creato e verificato un progetto e aver predisposto un backup:
$env:SUPABASE_URL = 'https://<project-ref>.supabase.co'
$env:SUPABASE_SERVICE_ROLE_KEY = '<chiave-server-segreta>'
python scripts/import_territorial_units_supabase.py --apply
```

Non salvare mai la chiave service role nel repository, nel frontend, nei JSON pubblici o negli strumenti di build statici. Lo script non stampa il valore della chiave. Le modifiche successive al registro vanno validate prima del dry run: un upsert aggiorna nomi e gerarchia dalla fonte locale, ma non cancella righe storiche dal database.

## Collegamento futuro al frontend

`frontend/config.js` è un segnaposto e non viene referenziato dal sito. `../.env.example` lascia vuoti URL e publishable key; non contiene chiavi reali. Quando si sceglierà un progetto, il frontend potrà usare soltanto URL e publishable key, con RLS attiva. La chiave service role resta server-side. Prima di caricare un client nel sito statico, va aggiornata la CSP `_headers` consentendo `connect-src` esclusivamente all'origine HTTPS del progetto. Non aggiungere provider JS esterni senza necessità: il sito attuale usa script locali.

Per auth vanno poi configurati URL email/redirect autorizzati e flussi di verifica email e recupero password. Nessuno di questi flussi è attivo oggi. Le notifiche sono solo preferenze nel modello dati; non esiste un servizio che le invii.

## Limiti e scelte di sicurezza

- Non sono state create utenze, API keys o un progetto Supabase remoto.
- L'import territoriale non è stato eseguito: il catalogo non è stato inserito in un database.
- Non ci sono autenticazione, upload, feed Supabase o moderazione attivi nel sito statico.
- Il registro decisioni non è modificabile dai ruoli applicativi e le scritture applicative passano da funzioni controllate.
- Non è ancora presente una coda per notifiche, anti-spam, rate limiting, verifica antimalware o workflow di appello.
- I test SQL documentano le verifiche automatiche, ma richiedono lo stack locale Supabase/Docker per essere eseguiti.

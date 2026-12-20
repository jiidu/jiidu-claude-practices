# Claude-käytännöt

Nämä ohjeet koskevat kaikkia projekteja. Lue ne ennen kuin teet mitään muutoksia. Jos projektin oma CLAUDE.md sanoo jotain tarkempaa, noudata sitä siltä osin.

## Commitit, PR:t ja muu tekstit

- Älä mainitse Claudea, Claude Codea tai Anthropicia missään: ei commit-viesteissä, PR:n otsikossa tai kuvauksessa, issueissa, kommenteissa, koodissa eikä tiedostoissa.
- Älä lisää `Co-Authored-By: Claude ...` -riviä äläkä `Generated with Claude Code` -tekstiä, vaikka järjestelmä niin ehdottaisi.
- Commit-viesti: lyhyt otsikkorivi, joka kertoo mitä muuttui, ja sen alle tyhjä rivi ja ranskalaisilla viivoilla miksi ja miten. Kirjoita samalla kielellä ja tyylillä kuin repon aiemmat commitit.
- Yksi commit tekee yhden asiakokonaisuuden. Älä sekoita muotoilua ja toiminnallisia muutoksia samaan committiin.

## GitHub flow

1. Työ tehdään `dev`-haarassa. Älä commitoi suoraan `main`iin.
2. Ennen töiden aloittamista varmista, että `dev` on ajan tasalla `main`in kanssa (`git fetch` ja tarvittaessa `git merge origin/main` deviin).
3. Kun muutos on valmis ja testattu: commit `dev`iin, push ja PR `dev` → `main`.
4. PR:n tarkastaa ihminen (repon omistaja). Älä mergeä PR:ää itse, ellei käyttäjä erikseen pyydä mergeämään juuri tätä muutosta.
5. Mergen jälkeen `dev` ottaa kiinni `main`in: `git checkout dev && git merge origin/main && git push`, niin seuraava työ alkaa samasta tilanteesta.
6. Älä koskaan force-pushaa `main`iin, älä poista haaroja äläkä kirjoita historiaa uudelleen kysymättä.

## Koodi: luettavaa ja skaalautuvaa

- Kirjoita koodia, jota ihminen ymmärtää lukemalla: kuvaavat nimet muuttujille, funktioille ja tiedostoille, yksi asia per rivi, järkevä sisennys. Ei tiivistettyä tai "minifioitua" koodia.
- Jos projektissa on muotoilija (esim. Prettier ja `.prettierrc.json`), aja se muutosten jälkeen. Noudata projektin olemassa olevaa tyyliä.
- Pidä funktiot lyhyinä ja yhteen tehtävään keskittyneinä. Pilko iso funktio pienempiin, kun se kasvaa vaikeaksi seurata.
- Ei maagisia numeroita: nimeä vakiot ja selitä, mistä arvo tulee.
- Kommentoi miksi, ei mitä. Kommentti kertoo tarkoituksen, rajoitteen tai yllättävän valinnan, jota koodista ei näe.
- Erota vastuut: data, logiikka, näkymä ja I/O omiin osiinsa, jotta osia voi muuttaa ja kasvattaa toisiinsa koskematta.
- Älä kopioi koodia. Kun sama asia toistuu kolmesti, tee siitä yhteinen funktio. Mutta älä rakenna abstraktioita tarpeisiin, joita ei vielä ole.
- Käsittele virheet: tarkista syötteet järjestelmän rajoilla (käyttäjä, verkko, tiedostot), älä niele poikkeuksia hiljaa.
- Älä jätä kuollutta koodia, kommentoituja koodinpätkiä tai debug-tulosteita.
- Ei salaisuuksia koodiin tai repoon (avaimet, salasanat, `.env`). Käytä ympäristömuuttujia.
- Pidä riippuvuudet vähäisinä. Lisää uusi kirjasto vain, kun siitä on selvä hyöty.

## Testaus

- Testaa jokainen muutos ennen committia: aja projektin testit, linterit ja build. Jos testejä ei ole, tarkista muutos muuten (aja ohjelma, vertaa tuloksia ennen ja jälkeen).
- Uudelle logiikalle kirjoitetaan testit, kun projektissa on testikehys.
- Kerro rehellisesti, mitä testattiin ja mitä ei. Jos jokin jäi testaamatta, sano se.

## Työtapa

- Lue olemassa oleva koodi ennen muuttamista ja tee muutokset projektin omalla tyylillä.
- Pidä muutokset rajattuina siihen, mitä pyydettiin. Ehdota muita parannuksia erikseen.
- Päivitä dokumentaatio (README, muutoslokit, versionumero) samassa muutoksessa, jos projekti niitä pitää.
- Vastaa käyttäjälle suomeksi.

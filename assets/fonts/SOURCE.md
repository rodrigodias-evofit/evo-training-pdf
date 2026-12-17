# Origem das fontes

As duas famílias vêm do repositório público `google/fonts`, no commit `ff5f6bca9517e1875f133deba6cc680c1212a936`. Os arquivos foram baixados em 17/12/2026.

A licença das duas é a SIL Open Font License 1.1, conferida nos arquivos `OFL.txt` e `METADATA.pb` de cada pasta de origem. Nenhuma das duas declara nome de fonte reservado. O `OFL.txt` desta pasta traz os dois avisos de direitos autorais e o texto da licença, que é o mesmo nas duas.

## Arquivos

| Arquivo | Origem | SHA-256 |
|---|---|---|
| `Barlow-Regular.ttf` | Cópia sem alteração de `https://raw.githubusercontent.com/google/fonts/ff5f6bca9517e1875f133deba6cc680c1212a936/ofl/barlow/Barlow-Regular.ttf` | `95aa02c7c43096e0dd44d787ba6216864a67157e402adab59b35572e0c1577ea` |
| `Barlow-Medium.ttf` | Cópia sem alteração de `https://raw.githubusercontent.com/google/fonts/ff5f6bca9517e1875f133deba6cc680c1212a936/ofl/barlow/Barlow-Medium.ttf` | `f8906f762cb73dca441da034bc363b2d8e2e68bc10d5c05e58717646c20cc4b4` |
| `Barlow-SemiBold.ttf` | Cópia sem alteração de `https://raw.githubusercontent.com/google/fonts/ff5f6bca9517e1875f133deba6cc680c1212a936/ofl/barlow/Barlow-SemiBold.ttf` | `86577cb32f8abe3673db53ca0f4221e6856751a4f6730c867e00f720f8bb1fc5` |
| `Oswald-Medium.ttf` | Instância gerada da fonte variável do Oswald | `6f7b5675ed6ab2225dc97b6a390ad82f582e63b1b05b49732c3cd7877ce05852` |
| `Oswald-SemiBold.ttf` | Instância gerada da fonte variável do Oswald | `eafab583787ca3ef1871f7f1a6c4129db2a9349c2684386068f2fea6cb601de0` |
| `Oswald-Bold.ttf` | Instância gerada da fonte variável do Oswald | `971e85bfa9171769481d209e0fe2122d67f73a0bc488718c5ebac676eb6002ce` |

## Como o Oswald foi gerado

A origem só publica o Oswald como fonte variável: `https://raw.githubusercontent.com/google/fonts/ff5f6bca9517e1875f133deba6cc680c1212a936/ofl/oswald/Oswald%5Bwght%5D.ttf`, com SHA-256 `5b38c246e255a12f5712d640d56bcced0472466fc68983d2d0410ec0457c2817`. O `scripts/build_fonts.py` (fonttools 4.69.1) gera os pesos 500, 600 e 700. Ele confere o SHA-256 da origem antes de gerar.

```
heavy docker run --rm --network none -v "<pasta com a fonte variável>:/in:ro" -v "$PWD/assets/fonts:/out" \
  evo-training-pdf:test python scripts/build_fonts.py "/in/Oswald[wght].ttf" /out
```

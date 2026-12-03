# New Computer Modern fonts used by the figures

New Computer Modern (NewCM), version 8.1.1, maintained by Antonis Tsolomitis.
Official package: https://ctan.org/pkg/newcomputermodern
Downloaded 8 September 2026 from https://ctan.net/fonts/newcomputermodern/otf/ .

The four OTF files in this directory are unmodified upstream font files:

- `NewCM08-Regular.otf`: Roman regular, 8-point optical design.
- `NewCM08-Italic.otf`: Roman italic, 8-point optical design.
- `NewCM10-Bold.otf`: Roman bold, 10-point optical design.
- `NewCM10-BoldItalic.otf`: Roman bold italic, 10-point optical design.

The 8-point design is appropriate to the figures' 7-9-point type. Matplotlib
registers these files locally, including the regular and italic faces used by
mathematical expressions. No system installation is needed.

These four fonts are covered by the upstream GUST Font License. The package-wide
`License.txt`, `GUST-FONT-LICENSE.txt`, `LPPL-1.3c.txt`, and `UPSTREAM-README.txt`
are retained here. The package-wide exceptions for NewCM10-Regular, Uncial and
Devanagari fonts concern faces that are not bundled here. Font copyright notices
are retained within each font and in the upstream documentation. Source fonts
are available at https://ctan.net/fonts/newcomputermodern/sfd.txz .

The fonts are third-party assets and retain their own terms. They do not change
the licensing of the author's manuscript, simulation code or data. Checksums for
each downloaded font are included in the package's root `SHA256SUMS`.

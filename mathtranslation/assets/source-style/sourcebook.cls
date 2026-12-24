\NeedsTeXFormat{LaTeX2e}
\ProvidesClass{sourcebook}[2026/12/15 Chinese translation specimen]
% Example only. Replace the measurements and counter rules from source evidence.
\DeclareOption*{\PassOptionsToClass{\CurrentOption}{ctexbook}}
\ProcessOptions\relax
\LoadClass[UTF8,scheme=plain,fontset=fandol,twoside,openany,10pt]{ctexbook}
\RequirePackage{geometry}
\geometry{paperwidth=158mm,paperheight=230mm,inner=22mm,outer=18mm,
  top=27mm,bottom=25mm,headheight=14pt,headsep=7mm,footskip=12mm}
\RequirePackage{amsmath,amssymb,amsthm,fancyhdr,emptypage}
\RequirePackage[unicode,bookmarksnumbered=true,hidelinks]{hyperref}
% Replace heading sizes with explicit \fontsize{<pt>}{<leading>}\selectfont
% computed from measured source heading/body ratios (do NOT guess \large/\Large).
\ctexset{
  chapter={name={第,章},number=\arabic{chapter},
           format=\raggedright\fontsize{22pt}{27pt}\selectfont\bfseries,
           beforeskip=12mm,afterskip=13mm},
  section={number=\arabic{section},
           format=\raggedright\fontsize{13.5pt}{17pt}\selectfont\bfseries}}
\renewcommand{\chaptermark}[1]{\markboth{\thechapter\quad #1}{}}
\renewcommand{\sectionmark}[1]{\markright{\arabic{section}\quad #1}}
\fancypagestyle{body}{%
  \fancyhf{}\fancyhead[LE,RO]{\small\thepage}%
  \fancyhead[CE]{\small\nouppercase{\leftmark}}%
  \fancyhead[CO]{\small\nouppercase{\rightmark}}%
  \renewcommand{\headrulewidth}{0pt}}
\fancypagestyle{plain}{\fancyhf{}\fancyfoot[C]{\small\thepage}%
  \renewcommand{\headrulewidth}{0pt}}
\pagestyle{body}
% Shared section.item sequence. Chapter stays in the destination ID.
\numberwithin{equation}{section}
\renewcommand{\theequation}{\arabic{section}.\arabic{equation}}
\renewcommand{\theHequation}{\theHsection.\arabic{equation}}
% IMPORTANT: Use \normalfont\kaishu (CJK-only switch), NEVER \itshape or
% \theoremstyle{plain}: under \itshape, CJK falls back to upright KaiTi while
% half-width punctuation (: ; , . ( ) ? !) and Latin labels render slanted.
\newtheoremstyle{bookstatement}{6pt}{6pt}{\normalfont\kaishu}{}%
  {\bfseries}{.}{.6em}{\thmnumber{#2 }\thmname{#1}\thmnote{ (#3)}}
\newtheoremstyle{bookdefinition}{6pt}{6pt}{\normalfont}{}%
  {\bfseries}{.}{.6em}{\thmnumber{#2 }\thmname{#1}\thmnote{ (#3)}}
\theoremstyle{bookstatement}
\newtheorem{theorem}[equation]{定理}
\newtheorem{lemma}[equation]{引理}
\theoremstyle{bookdefinition}
\newtheorem{definition}[equation]{定义}
\newtheorem*{remark*}{注}
\renewcommand{\proofname}{证明}

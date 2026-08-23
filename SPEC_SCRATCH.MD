# Architecture
- Concepts
    - vocab: a word to be learned, has a translation to english, can be for grouping of vocab e.g. cooking, home etc.
    - sentence: valid phrases that contain vocab
    - grammar: not a first-order data concept, only explained in article style

- SRS: use https://github.com/open-spaced-repetition/py-fsrs

- Tech
    - data stored as plaintext (txt, csv, markdown?)
    - article-style segments stroed as markdown
    - If database needed, should be ephemeral, data loaded quickly from flat files into sqlite or similar
    - website should be modern, responsive, maybe a little interactive, but mostly a static site suitable for github pages
    - site will be compiled with a compile stap into static assets
    - python (3.13, uv) should be used for scripting, and any database interactions or backend data models (e.g. for integration with SRS)


# Layout
- Tabs across top: Vocab / Grammar / Flashcards
- Sections down left


# Misc
    - Try to keep everything parameterized by language so that it would be easy to abstract into a more general framework
    - But do everything as english->italian

# Ideas
- Use Fluent Forever approach where possible (maybe most relevant to the flashcards)



# Plan
- Start with just static site and the most basic
    - Vocab: Greetings, People/Pronouns
    - Grammar: 1 article on basic ‘Am’ verb

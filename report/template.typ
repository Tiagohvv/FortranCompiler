// The project function defines how your document looks.
// It takes your content and some metadata and formats it.
// Go ahead and customize it to your liking!
#let project(title: "", authors: (), logo: "", body) = {
  // Set the document's basic properties.
  

  set text(font: "New Computer Modern", lang: "pt")
  show math.equation: set text(weight: 400)

  // Title page.
  // The page can contain a logo if you pass one with `logo: "logo.png"`.
  v(0fr)
  if logo != none {
    align(right, image(logo, width: 29%))
  }
  v(15fr)
  set align(center)
  text(1.6em, weight: 1000, title)

  v(12fr)
  // Author information.
  pad(
    top: 0.7em,
    right: 0%,
    grid(
      columns: (1fr,) * calc.min(4, authors.len()),
      gutter: 1em,
      ..authors.map(author => align(center, strong(author))),
    ),
  )

  v(2.4fr)
  pagebreak()
  v(1em)
  set text(font: "New Computer Modern", lang: "pt", size: 12pt)
  // Table of contents.
  outline(depth: 3, title: "Índice")
  pagebreak()


  set align(left)
  
  // Main body.
  set text(font: "New Computer Modern", lang: "pt", size: 11pt)
  set par(justify: true)

  body
}
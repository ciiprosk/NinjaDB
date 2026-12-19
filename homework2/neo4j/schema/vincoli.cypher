// Vincolo di unicità per THEME
CREATE CONSTRAINT theme_name_unique IF NOT EXISTS
FOR (t:Theme)
REQUIRE t.name IS UNIQUE;

// Vincolo di unicità per GENRE
CREATE CONSTRAINT genre_name_unique IF NOT EXISTS
FOR (g:Genre)
REQUIRE g.name IS UNIQUE;

// Vincolo di unicità per FRANCHISE
CREATE CONSTRAINT franchise_name_unique IF NOT EXISTS
FOR (f:Franchise)
REQUIRE f.name IS UNIQUE;


// Vincolo di unicità per COLLECTION

CREATE CONSTRAINT collection_name_unique IF NOT EXISTS
FOR (c:Collection)
REQUIRE c.name IS UNIQUE;


// Vincolo di unicità per PLATFORM
CREATE CONSTRAINT platform_canonical_name_unique IF NOT EXISTS
FOR (p:Platform)
REQUIRE p.canonical_name IS UNIQUE;

//Vincolo di Developers
CREATE CONSTRAINT developer_company_id_unique IF NOT EXISTS
FOR (d:Developer)
REQUIRE d.company_id IS UNIQUE;

CREATE CONSTRAINT category_id_unique IF NOT EXISTS
FOR (c:Category)
REQUIRE c.category_id IS UNIQUE;

-- PostgreSQL DDL generated from publisher/db.py


CREATE TABLE books (
	id UUID NOT NULL, 
	title VARCHAR(200) NOT NULL, 
	is_beta BOOLEAN NOT NULL, 
	PRIMARY KEY (id)
)

;


CREATE TABLE users (
	id UUID NOT NULL, 
	email VARCHAR(254) NOT NULL, 
	role VARCHAR(20) NOT NULL, 
	active BOOLEAN NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_user_role CHECK (role IN ('author','reviewer','editor','customer','publisher')), 
	UNIQUE (email)
)

;


CREATE TABLE book_authors (
	book_id UUID NOT NULL, 
	author_id UUID NOT NULL, 
	PRIMARY KEY (book_id, author_id), 
	FOREIGN KEY(book_id) REFERENCES books (id), 
	FOREIGN KEY(author_id) REFERENCES users (id)
)

;


CREATE TABLE chapters (
	id UUID NOT NULL, 
	book_id UUID NOT NULL, 
	position INTEGER NOT NULL, 
	title VARCHAR(200) NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_chapter_position UNIQUE (book_id, position), 
	CONSTRAINT ck_chapter_position CHECK (position > 0), 
	FOREIGN KEY(book_id) REFERENCES books (id)
)

;


CREATE TABLE chapter_versions (
	id UUID NOT NULL, 
	chapter_id UUID NOT NULL, 
	author_id UUID NOT NULL, 
	version_no INTEGER NOT NULL, 
	storage_key VARCHAR(500) NOT NULL, 
	state VARCHAR(20) NOT NULL, 
	created_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_chapter_version UNIQUE (chapter_id, version_no), 
	CONSTRAINT ck_version_state CHECK (state IN ('draft','published')), 
	CONSTRAINT ck_version_no CHECK (version_no > 0), 
	FOREIGN KEY(chapter_id) REFERENCES chapters (id), 
	FOREIGN KEY(author_id) REFERENCES users (id), 
	UNIQUE (storage_key)
)

;


CREATE TABLE releases (
	id UUID NOT NULL, 
	version_id UUID NOT NULL, 
	publisher_id UUID NOT NULL, 
	released_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	PRIMARY KEY (id), 
	UNIQUE (version_id), 
	FOREIGN KEY(version_id) REFERENCES chapter_versions (id), 
	FOREIGN KEY(publisher_id) REFERENCES users (id)
)

;


CREATE TABLE outbox_events (
	id UUID NOT NULL, 
	release_id UUID NOT NULL, 
	event_type VARCHAR(100) NOT NULL, 
	schema_version INTEGER NOT NULL, 
	payload JSONB NOT NULL, 
	occurred_at TIMESTAMP WITH TIME ZONE NOT NULL, 
	published_at TIMESTAMP WITH TIME ZONE, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_schema_version CHECK (schema_version > 0), 
	UNIQUE (release_id), 
	FOREIGN KEY(release_id) REFERENCES releases (id)
)

;
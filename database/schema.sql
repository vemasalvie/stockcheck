-- StockCheck: five domain tables plus Django infrastructure; DDL only.
PRAGMA foreign_keys=ON;
BEGIN TRANSACTION;
CREATE TABLE "auth_group" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "name" varchar(150) NOT NULL UNIQUE);

CREATE TABLE "auth_group_permissions" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "group_id" integer NOT NULL REFERENCES "auth_group" ("id") DEFERRABLE INITIALLY DEFERRED, "permission_id" integer NOT NULL REFERENCES "auth_permission" ("id") DEFERRABLE INITIALLY DEFERRED);

CREATE TABLE "auth_permission" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "content_type_id" integer NOT NULL REFERENCES "django_content_type" ("id") DEFERRABLE INITIALLY DEFERRED, "codename" varchar(100) NOT NULL, "name" varchar(255) NOT NULL);

CREATE TABLE "categories" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "name" varchar(80) NOT NULL UNIQUE, CONSTRAINT "category_nonempty_name" CHECK (NOT ("name" = '')));

CREATE TABLE "django_content_type" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "app_label" varchar(100) NOT NULL, "model" varchar(100) NOT NULL);

CREATE TABLE "django_migrations" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "app" varchar(255) NOT NULL, "name" varchar(255) NOT NULL, "applied" datetime NOT NULL);

CREATE TABLE "products" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "name" varchar(100) NOT NULL, "unit_cost_fen" integer unsigned NOT NULL CHECK ("unit_cost_fen" >= 0), "current_stock" integer unsigned NOT NULL CHECK ("current_stock" >= 0), "buffer_days" integer unsigned NOT NULL CHECK ("buffer_days" >= 0), "active" bool NOT NULL, "created_at" datetime NOT NULL, "category_id" integer NOT NULL REFERENCES "categories" ("id") DEFERRABLE INITIALLY DEFERRED, "supplier_id" integer NOT NULL REFERENCES "suppliers" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "product_nonempty_name" CHECK (NOT ("name" = '')));

CREATE TABLE "suppliers" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "name" varchar(100) NOT NULL, "contact" varchar(120) NOT NULL, "lead_time" integer unsigned NOT NULL CHECK ("lead_time" >= 0), CONSTRAINT "supplier_positive_lead" CHECK ("lead_time" >= 1), CONSTRAINT "supplier_nonempty_name" CHECK (NOT ("name" = '')));

CREATE TABLE "transactions" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "type" varchar(7) NOT NULL, "quantity" integer unsigned NOT NULL CHECK ("quantity" >= 0), "transaction_date" date NOT NULL, "created_at" datetime NOT NULL, "product_id" integer NOT NULL REFERENCES "products" ("id") DEFERRABLE INITIALLY DEFERRED, "user_id" integer NOT NULL REFERENCES "users" ("id") DEFERRABLE INITIALLY DEFERRED, CONSTRAINT "transaction_positive_quantity" CHECK ("quantity" >= 1), CONSTRAINT "transaction_valid_type" CHECK ("type" IN ('SALE', 'RESTOCK')));

CREATE TABLE "users" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "password" varchar(128) NOT NULL, "last_login" datetime NULL, "is_superuser" bool NOT NULL, "first_name" varchar(150) NOT NULL, "last_name" varchar(150) NOT NULL, "is_staff" bool NOT NULL, "is_active" bool NOT NULL, "date_joined" datetime NOT NULL, "email" varchar(100) NOT NULL UNIQUE, "name" varchar(80) NOT NULL, "role" varchar(5) NOT NULL, "token_version" integer unsigned NOT NULL CHECK ("token_version" >= 0), CONSTRAINT "user_valid_role" CHECK ("role" IN ('USER', 'ADMIN')), CONSTRAINT "user_nonempty_name" CHECK (NOT ("name" = '')));

CREATE TABLE "users_groups" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "user_id" integer NOT NULL REFERENCES "users" ("id") DEFERRABLE INITIALLY DEFERRED, "group_id" integer NOT NULL REFERENCES "auth_group" ("id") DEFERRABLE INITIALLY DEFERRED);

CREATE TABLE "users_user_permissions" ("id" integer NOT NULL PRIMARY KEY AUTOINCREMENT, "user_id" integer NOT NULL REFERENCES "users" ("id") DEFERRABLE INITIALLY DEFERRED, "permission_id" integer NOT NULL REFERENCES "auth_permission" ("id") DEFERRABLE INITIALLY DEFERRED);

CREATE INDEX "auth_group_permissions_group_id_b120cbf9" ON "auth_group_permissions" ("group_id");

CREATE UNIQUE INDEX "auth_group_permissions_group_id_permission_id_0cd325b0_uniq" ON "auth_group_permissions" ("group_id", "permission_id");

CREATE INDEX "auth_group_permissions_permission_id_84c5c92e" ON "auth_group_permissions" ("permission_id");

CREATE INDEX "auth_permission_content_type_id_2f476e4b" ON "auth_permission" ("content_type_id");

CREATE UNIQUE INDEX "auth_permission_content_type_id_codename_01ab375a_uniq" ON "auth_permission" ("content_type_id", "codename");

CREATE UNIQUE INDEX "django_content_type_app_label_model_76bd3d3b_uniq" ON "django_content_type" ("app_label", "model");

CREATE INDEX "movement_product_date" ON "transactions" ("product_id", "transaction_date");

CREATE INDEX "products_category_id_a7a3a156" ON "products" ("category_id");

CREATE INDEX "products_supplier_id_ae23c972" ON "products" ("supplier_id");

CREATE INDEX "transactions_product_id_b82fbdba" ON "transactions" ("product_id");

CREATE INDEX "transactions_user_id_766cc893" ON "transactions" ("user_id");

CREATE UNIQUE INDEX "user_email_case_insensitive" ON "users" ((LOWER("email")));

CREATE INDEX "users_groups_group_id_2f3517aa" ON "users_groups" ("group_id");

CREATE INDEX "users_groups_user_id_f500bee5" ON "users_groups" ("user_id");

CREATE UNIQUE INDEX "users_groups_user_id_group_id_fc7788e8_uniq" ON "users_groups" ("user_id", "group_id");

CREATE INDEX "users_user_permissions_permission_id_6d08dcd2" ON "users_user_permissions" ("permission_id");

CREATE INDEX "users_user_permissions_user_id_92473840" ON "users_user_permissions" ("user_id");

CREATE UNIQUE INDEX "users_user_permissions_user_id_permission_id_3b86cbdf_uniq" ON "users_user_permissions" ("user_id", "permission_id");
COMMIT;

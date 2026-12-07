import duckdb

con = duckdb.connect()
con.execute("ATTACH 'retail.duckdb' as retail (READ_ONLY)")
con.execute("USE retail")
con.execute("INSTALL ui; LOAD ui; CALL start_ui();")
input("DuckDB UI is running. Press Enter to stop. /n")
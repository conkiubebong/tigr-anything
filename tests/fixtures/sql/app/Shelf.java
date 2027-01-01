import android.database.sqlite.SQLiteDatabase;

class Shelf {
    static final String TABLE = "shelf";
    static final String KEY_ID = "_id";
    static final String KEY_LABEL = "label";
    private static final String KEYS = KEY_ID + ", " + KEY_LABEL;
    private static final String CREATE = "CREATE TABLE " + TABLE + " ("
            + KEY_ID + " INTEGER PRIMARY KEY AUTOINCREMENT, "
            + KEY_LABEL + " TEXT DEFAULT '" + Defaults.label() + "', "
            + "room TEXT)";

    void create(SQLiteDatabase db) {
        db.execSQL(CREATE);
        db.execSQL("CREATE INDEX shelf_label ON " + TABLE + "(" + KEY_LABEL + ")");
    }

    void use(SQLiteDatabase db, String other, Values v) {
        db.rawQuery("SELECT " + KEYS + " FROM " + TABLE + " WHERE " + KEY_ID + " = ?", null);
        db.insert(TABLE, null, v);
        db.update("shelf", v, KEY_ID + " = ?", null);
        db.delete(Shelf.TABLE, null, null);
        db.query(TABLE, null, null, null, null, null, null);
        v.insert(0, "x");
        db.delete(other, null, null);
        db.execSQL(buildIt(other));
        toast("Delete from the list?");
        String s = "Update failed".replace("a", "b");
        db.rawQuery("""
                SELECT *
                FROM shelf
                """, null);
    }

    void count(SQLiteDatabase db) {
        db.execSQL(String.format("DELETE FROM %s WHERE %s = 0", TABLE, KEY_ID));
    }
}

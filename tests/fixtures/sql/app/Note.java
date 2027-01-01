import androidx.room.*;

@Entity(tableName = "note", indices = {@Index("pinned"), @Index(value = {"note_title"}, unique = true)})
public class Note {
    public static final String HINT = "none";
    @PrimaryKey
    @NonNull
    public String id = "";
    @ColumnInfo(name = "note_title")
    public String title;
    public boolean pinned;
    public double weight = 1d;
    @Ignore
    public int cached;
    transient int other;

    public Note() {}
    public String label() { return title; }
}

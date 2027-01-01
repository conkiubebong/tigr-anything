import androidx.room.Dao;
import androidx.room.Delete;
import androidx.room.Insert;
import androidx.room.Query;

import java.util.List;

@Dao
public interface NoteDao {

    @Query("SELECT n.* FROM note n "
         + "JOIN tag_link t ON t.note_id = n.id")
    List<Note> tagged();

    @Insert(onConflict = 1)
    void add(Note note);

    @Delete
    void remove(List<Note> notes);
}

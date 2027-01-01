import androidx.room.*

@Entity(
    tableName = TagLink.TABLE,
    primaryKeys = [TagLink.NOTE, "tag"],
    foreignKeys = [ForeignKey(entity = Note::class, parentColumns = ["id"], childColumns = [TagLink.NOTE])],
    indices = [Index("tag")]
)
data class TagLink(
    @ColumnInfo(name = NOTE) val noteId: String,
    val tag: String,
    var position: Int = 0
) {
    val shown: String get() = tag

    @Ignore
    var seen: Boolean = false

    companion object {
        const val TABLE = "tag_link"
        const val NOTE = "note_id"
    }
}

interface BaseDao<T> {
    @Update
    fun change(item: T)
}

@Dao
interface TagDao : BaseDao<TagLink> {
    // SELECT * FROM commented
    @Query("""SELECT * FROM ${TagLink.TABLE} WHERE tag = :tag""")
    fun byTag(tag: String): List<TagLink>
}

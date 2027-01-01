package fx

class RowAdapter {
    fun bind(parent: ViewGroup) {
        val row = RowEntryBinding.inflate(inflater, parent, false)
        row.root.tag = this
        row.titleText.setOnLongClickListener { true }
    }
}
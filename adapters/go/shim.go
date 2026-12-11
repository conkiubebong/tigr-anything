// Loading the Tigr library and decoding its replies. @P@ prefixes every name.

var @P@Once sync.Once
var @P@Lock sync.Mutex
var @P@Call, @P@Read *syscall.Proc

// @P@Ready loads the embedded library once. False means: use the Go original.
func @P@Ready() bool {
	@P@Once.Do(func() {
		if os.Getenv("TIGR_ANYTHING_DISABLE") != "" {
			return
		}
		call, read, err := @P@Load()
		if err != nil {
			fmt.Fprintln(os.Stderr, "tigr-anything: using the Go original:", err)
			return
		}
		@P@Call, @P@Read = call, read
	})
	return @P@Call != nil
}

func @P@Load() (*syscall.Proc, *syscall.Proc, error) {
	folder := filepath.Join(os.TempDir(), "tigr-anything", "@HASH@")
	path := filepath.Join(folder, "@UNIT@.dll")
	if found, err := os.ReadFile(path); err != nil || !bytes.Equal(found, @P@Library) {
		if err := os.MkdirAll(folder, 0o700); err != nil {
			return nil, nil, err
		}
		if err := os.WriteFile(path, @P@Library, 0o700); err != nil {
			return nil, nil, err
		}
	}
	dll, err := syscall.LoadDLL(path)
	if err != nil {
		return nil, nil, err
	}
	var procs [3]*syscall.Proc
	for i, name := range []string{"ta_contract", "ta_call", "ta_read"} {
		if procs[i], err = dll.FindProc(name); err != nil {
			return nil, nil, err
		}
	}
	buffer := make([]byte, 65536)
	size, _, _ := procs[0].Call(uintptr(unsafe.Pointer(&buffer[0])), uintptr(len(buffer)))
	if int64(size) < 0 || string(buffer[:size]) != @CONTRACT@ {
		return nil, nil, errors.New("the library was built for a different signature")
	}
	return procs[1], procs[2], nil
}

// @P@Run sends one request and returns the decoded reply.
func @P@Run(request string) map[string]any {
	input := []byte(request)
	@P@Lock.Lock()
	defer @P@Lock.Unlock()
	size, _, _ := @P@Call.Call(uintptr(unsafe.Pointer(&input[0])), uintptr(len(input)))
	if int64(size) < 0 {
		panic("tigr-anything: the library rejected the request")
	}
	output := make([]byte, int(size)+1)
	copied, _, _ := @P@Read.Call(uintptr(unsafe.Pointer(&output[0])), size)
	if copied != size {
		panic("tigr-anything: the library reply was truncated")
	}
	parser := &@P@Parser{text: string(output[:size])}
	return parser.value().(map[string]any)
}

type @P@Parser struct {
	text string
	at   int
}

// value reads the compact JSON the bridge writes.
func (p *@P@Parser) value() any {
	for p.text[p.at] == ' ' {
		p.at++
	}
	switch p.text[p.at] {
	case '{':
		out := map[string]any{}
		p.at++
		for p.text[p.at] != '}' {
			key := p.value().(string)
			p.at++ // ':'
			out[key] = p.value()
			if p.text[p.at] == ',' {
				p.at++
			}
		}
		p.at++
		return out
	case '[':
		out := []any{}
		p.at++
		for p.text[p.at] != ']' {
			out = append(out, p.value())
			if p.text[p.at] == ',' {
				p.at++
			}
		}
		p.at++
		return out
	case '"':
		var units []uint16
		p.at++
		for p.text[p.at] != '"' {
			c := p.text[p.at]
			p.at++
			if c == '\\' {
				c = p.text[p.at]
				p.at++
				if c == 'u' {
					code, _ := strconv.ParseUint(p.text[p.at:p.at+4], 16, 16)
					units = append(units, uint16(code))
					p.at += 4
					continue
				}
				if i := strings.IndexByte("nrtbf", c); i >= 0 {
					c = "\n\r\t\b\f"[i]
				}
			}
			units = append(units, uint16(c))
		}
		p.at++
		return string(utf16.Decode(units))
	}
	start := p.at
	for p.at < len(p.text) && !strings.ContainsRune(",]}", rune(p.text[p.at])) {
		p.at++
	}
	word := p.text[start:p.at]
	switch word {
	case "true":
		return true
	case "false":
		return false
	case "null":
		return nil
	}
	if i, err := strconv.ParseInt(word, 10, 64); err == nil {
		return i
	}
	f, _ := strconv.ParseFloat(word, 64)
	return f
}

// @P@Set stores a decoded value, keeping the caller's slices and maps where it can.
func @P@Set(target reflect.Value, value any) {
	switch target.Kind() {
	case reflect.Int, reflect.Int8, reflect.Int16, reflect.Int32, reflect.Int64:
		if target.OverflowInt(value.(int64)) {
			panic("tigr-anything: integer out of range")
		}
		target.SetInt(value.(int64))
	case reflect.Uint, reflect.Uint8, reflect.Uint16, reflect.Uint32, reflect.Uint64:
		if value.(int64) < 0 || target.OverflowUint(uint64(value.(int64))) {
			panic("tigr-anything: integer out of range")
		}
		target.SetUint(uint64(value.(int64)))
	case reflect.Float32, reflect.Float64:
		if i, ok := value.(int64); ok {
			target.SetFloat(float64(i))
		} else {
			target.SetFloat(value.(float64))
		}
	case reflect.Bool:
		target.SetBool(value.(bool))
	case reflect.String:
		target.SetString(value.(string))
	case reflect.Slice:
		items := value.([]any)
		if target.CanSet() && (target.IsNil() || target.Len() != len(items)) {
			target.Set(reflect.MakeSlice(target.Type(), len(items), len(items)))
		}
		for i := 0; i < len(items) && i < target.Len(); i++ {
			@P@Set(target.Index(i), items[i])
		}
	case reflect.Map:
		items := value.(map[string]any)
		if target.IsNil() {
			if !target.CanSet() {
				return
			}
			target.Set(reflect.MakeMap(target.Type()))
		}
		for _, key := range target.MapKeys() {
			if _, kept := items[key.String()]; !kept {
				target.SetMapIndex(key, reflect.Value{})
			}
		}
		for key, item := range items {
			element := reflect.New(target.Type().Elem()).Elem()
			if old := target.MapIndex(reflect.ValueOf(key)); old.IsValid() {
				element.Set(old)
			}
			@P@Set(element, item)
			target.SetMapIndex(reflect.ValueOf(key), element)
		}
	}
}

// @P@Fits reports whether an argument survives the boundary unchanged.
func @P@Fits(v reflect.Value) bool {
	switch v.Kind() {
	case reflect.Uint, reflect.Uint64:
		return v.Uint() <= math.MaxInt64
	case reflect.Float32, reflect.Float64:
		return !math.IsNaN(v.Float()) && !math.IsInf(v.Float(), 0)
	case reflect.String:
		return utf8.ValidString(v.String())
	case reflect.Slice:
		for i := 0; i < v.Len(); i++ {
			if !@P@Fits(v.Index(i)) {
				return false
			}
		}
	case reflect.Map:
		for _, key := range v.MapKeys() {
			if !@P@Fits(key) || !@P@Fits(v.MapIndex(key)) {
				return false
			}
		}
	}
	return true
}

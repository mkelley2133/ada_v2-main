#Requires AutoHotkey v2.0
#SingleInstance Force

cmdFile := A_ScriptDir "\\commands.txt"
lastPos := 0

SetTimer(ProcessCommands, 30)

ProcessCommands() {
    global cmdFile, lastPos
    if !FileExist(cmdFile) {
        return
    }

    f := FileOpen(cmdFile, "r")
    if !IsObject(f) {
        return
    }

    if (lastPos > f.Length) {
        lastPos := 0
    }

    f.Pos := lastPos
    while !f.AtEOF {
        line := Trim(f.ReadLine(), "`r`n`t ")
        if (line = "") {
            continue
        }

        parts := StrSplit(line, ",")
        if (parts.Length < 3) {
            continue
        }
        type := parts[1]
        x := Integer(parts[2])
        y := Integer(parts[3])

        if (type = "click") {
            MouseMove x, y, 0
            Click
        } else if (type = "move") {
            MouseMove x, y, 0
        }
    }

    lastPos := f.Pos
    f.Close()

    ; Prevent file from growing forever
    if (lastPos > 500000) {
        try {
            FileDelete cmdFile
        }
        lastPos := 0
    }
}

Set Shell = CreateObject("WScript.Shell")
Set FSO = CreateObject("Scripting.FileSystemObject")
Shell.CurrentDirectory = FSO.GetParentFolderName(WScript.ScriptFullName)
If Not FSO.FileExists(".venv\Scripts\pythonw.exe") Then
 MsgBox "Lance Installer.cmd avant ce script.", 48, "File Indexer"
Else
 Shell.Run """.venv\Scripts\pythonw.exe"" ""indexer.py""", 0, False
End If

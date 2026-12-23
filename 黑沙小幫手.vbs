' Double-click to start BDO Helper without a CMD window.
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
shell.CurrentDirectory = fso.GetParentFolderName(WScript.ScriptFullName)
On Error Resume Next
shell.Run "pyw main.py", 0, False
If Err.Number <> 0 Then
    Err.Clear
    shell.Run "pythonw main.py", 0, False
    If Err.Number <> 0 Then
        MsgBox "Python not found. Please install Python from python.org " & _
               "(check 'Add python.exe to PATH'), then double-click again.", _
               vbExclamation, "BDO Helper"
    End If
End If

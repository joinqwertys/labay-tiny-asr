Set sh = CreateObject("WScript.Shell")
root = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)
If Not Alive() Then
  sh.Run """" & root & "\python\python.exe"" -E -s """ & root & "\app\server.py""", 1, False
  For i = 1 To 60
    WScript.Sleep 500
    If Alive() Then Exit For
  Next
End If
If Alive() Then
  sh.Run "http://127.0.0.1:7878/"
Else
  MsgBox "Labay Tiny ASR did not start. See " & root & "\app\server.log"
End If
Function Alive()
  On Error Resume Next
  Set h = CreateObject("MSXML2.ServerXMLHTTP.6.0")
  h.setTimeouts 1000, 1000, 1000, 2000
  h.open "GET", "http://127.0.0.1:7878/api/langs", False
  h.send
  Alive = (Err.Number = 0)
  If Alive Then Alive = (h.status = 200)
End Function

using ACadSharp; using ACadSharp.IO;
NotificationEventHandler log = (s, e) => { if (e.NotificationType != NotificationType.NotImplemented) Console.WriteLine($"{e.NotificationType}: {e.Message}"); };
var doc = DxfReader.Read(args[0], log);
doc.Header.Version = ACadVersion.AC1015;
using (var w = new DwgWriter(args[1], doc)) { w.OnNotification += log; w.Write(); }
var back = DwgReader.Read(args[1], log);
foreach (var g in back.Entities.GroupBy(e => e.GetType().Name)) Console.WriteLine($"{g.Key} {g.Count()}");
Console.WriteLine("dims with block: " + back.Entities.OfType<ACadSharp.Entities.Dimension>().Count(d => d.Block != null && d.Block.Entities.Count() > 0));

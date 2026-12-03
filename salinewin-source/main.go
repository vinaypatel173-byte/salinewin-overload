package main

import (
	"bytes"
	_ "embed"
	"net"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"sync/atomic"
	"time"
)

//go:embed index.html
var page []byte

const heartbeat = `<script>
(function(){function p(){fetch('/ping',{cache:'no-store'}).catch(function(){})}
p();setInterval(p,2000);})();
</script>`

var lastPing int64

func fileExists(p string) bool {
	st, err := os.Stat(p)
	return err == nil && !st.IsDir()
}

func findBrowser() string {
	var roots []string
	for _, k := range []string{"ProgramFiles(x86)", "ProgramFiles", "LocalAppData"} {
		if v := os.Getenv(k); v != "" {
			roots = append(roots, v)
		}
	}
	rel := []string{
		`Microsoft\Edge\Application\msedge.exe`,
		`Google\Chrome\Application\chrome.exe`,
		`BraveSoftware\Brave-Browser\Application\brave.exe`,
	}
	for _, r := range rel {
		for _, root := range roots {
			p := filepath.Join(root, r)
			if fileExists(p) {
				return p
			}
		}
	}
	return ""
}

func main() {
	ln, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		os.Exit(1)
	}
	url := "http://" + ln.Addr().String() + "/"

	exe, _ := os.Executable()
	exeDir := filepath.Dir(exe)
	html := bytes.Replace(page, []byte("</body>"), []byte(heartbeat+"</body>"), 1)

	mux := http.NewServeMux()
	mux.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/" {
			http.NotFound(w, r)
			return
		}
		w.Header().Set("Content-Type", "text/html; charset=utf-8")
		w.Header().Set("Cache-Control", "no-store")
		w.Write(html)
	})
	mux.HandleFunc("/salinewin-overload.mp3", func(w http.ResponseWriter, r *http.Request) {
		p := filepath.Join(exeDir, "salinewin-overload.mp3")
		if !fileExists(p) {
			http.NotFound(w, r)
			return
		}
		http.ServeFile(w, r, p)
	})
	mux.HandleFunc("/ping", func(w http.ResponseWriter, r *http.Request) {
		atomic.StoreInt64(&lastPing, time.Now().UnixNano())
		w.WriteHeader(http.StatusNoContent)
	})
	go http.Serve(ln, mux)

	profile, _ := os.MkdirTemp("", "salinewin-")
	if profile != "" {
		defer os.RemoveAll(profile)
	}

	var cmd *exec.Cmd
	if b := findBrowser(); b != "" {
		cmd = exec.Command(b,
			"--app="+url,
			"--user-data-dir="+profile,
			"--autoplay-policy=no-user-gesture-required",
			"--no-first-run",
			"--no-default-browser-check",
			"--window-size=1100,750",
		)
	} else {
		cmd = exec.Command("rundll32", "url.dll,FileProtocolHandler", url)
	}
	cmd.Start()

	start := time.Now()
	for {
		time.Sleep(1 * time.Second)
		lp := atomic.LoadInt64(&lastPing)
		if lp == 0 {
			if time.Since(start) > 40*time.Second {
				break
			}
			continue
		}
		if time.Since(time.Unix(0, lp)) > 8*time.Second {
			break
		}
	}
	if cmd.Process != nil {
		cmd.Process.Kill()
	}
}

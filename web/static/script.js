const $ = (s)=>document.querySelector(s);
const statusEl = $('#status');
const led = $('#led');
const qEl = $('#question');
const logEl = $('#log');
const wave = $('#wave');
const btnStart = $('#start');
const btnAnswer = $('#answer');
const btnFinalize = $('#finalize');
const textInputContainer = $('#textInputContainer');
const textInput = $('#textInput');
const submitText = $('#submitText');

let sessionId = null;
let topics = [];
let topicIdx = 0;
let mediaRecorder = null;
let chunks = [];
let useServerTTS = true; // probed on first use

async function ttsSay(text){
	if(!text) return;
	try{
		if(useServerTTS){
			const u = new URL('/api/tts', window.location.origin);
			u.searchParams.set('text', text);
			const r = await fetch(u.toString());
			if(r.ok && r.headers.get('content-type')?.includes('audio/mpeg')){
				const buf = await r.arrayBuffer();
				const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
				const decoded = await audioCtx.decodeAudioData(buf);
				const src = audioCtx.createBufferSource();
				src.buffer = decoded; src.connect(audioCtx.destination); src.start();
				return;
			}
		}
	}catch(e){
		useServerTTS = false;
	}
	// fallback to browser TTS
	const u = new SpeechSynthesisUtterance(text);
	u.rate = 1.0; u.pitch = 1.0; u.volume = 1.0;
	speechSynthesis.speak(u);
}

function appendLog(line){
	logEl.textContent += line + '\n';
	logEl.scrollTop = logEl.scrollHeight;
}

function setActive(on){
	statusEl.textContent = on ? 'Listening…' : 'Idle';
	led.classList.toggle('active', on);
	wave.style.opacity = on ? 1 : 0.25;
}

async function startSession(){
	const r = await fetch('/api/start', {method:'POST'});
	const data = await r.json();
	sessionId = data.session_id; topics = data.topics; topicIdx = 0;
	appendLog(`Session: ${sessionId}`);
	qEl.textContent = data.greeting;
	ttsSay(data.greeting);
	btnAnswer.disabled = false;
}

async function nextQuestion(){
	const r = await fetch(`/api/next_question?session_id=${sessionId}&topic_idx=${topicIdx}`);
	const data = await r.json();
	qEl.textContent = data.question;
	ttsSay(data.question);
}

async function postAnswerAudio(blob){
	console.log('DEBUG: Sending audio answer, blob size:', blob.size, 'type:', blob.type);
	const fd = new FormData();
	fd.append('file', blob, `ans-${topicIdx}.webm`);
	
	const url = `/api/answer?session_id=${encodeURIComponent(sessionId)}&topic_idx=${topicIdx}`;
	console.log('DEBUG: Sending to URL:', url);
	
	try {
		const r = await fetch(url, {method:'POST', body: fd});
		console.log('DEBUG: Response status:', r.status);
		if (!r.ok) {
			const errorText = await r.text();
			console.error('DEBUG: Error response:', errorText);
			throw new Error(`HTTP ${r.status}: ${errorText}`);
		}
		return await r.json();
	} catch (error) {
		console.error('DEBUG: Fetch error:', error);
		throw error;
	}
}



async function finalize(){
	const r = await fetch(`/api/finalize?session_id=${encodeURIComponent(sessionId)}`, {method:'POST'});
	const data = await r.json().catch(()=>({}));
	return data;
}

async function startRecording(){
	console.log('DEBUG: Starting recording...');
	try {
		const stream = await navigator.mediaDevices.getUserMedia({audio:true});
		console.log('DEBUG: Got audio stream:', stream);
		mediaRecorder = new MediaRecorder(stream);
		chunks = [];
		mediaRecorder.ondataavailable = e=>{ 
			console.log('DEBUG: Data available, size:', e.data.size);
			if(e.data.size>0) chunks.push(e.data); 
		};
		mediaRecorder.onstop = async ()=>{
			console.log('DEBUG: Recording stopped, chunks:', chunks.length);
			const blob = new Blob(chunks, {type:'audio/webm'});
			console.log('DEBUG: Created blob, size:', blob.size, 'type:', blob.type);
			setActive(false);
			try {
				const res = await postAnswerAudio(blob);
				appendLog('You: ' + res.text);
				if(res.ack){ appendLog('Agent: ' + res.ack); ttsSay(res.ack); }
				if(res.follow){ appendLog('Agent: ' + res.follow); ttsSay(res.follow); }
				topicIdx++;
				if(topicIdx < topics.length){
					await nextQuestion();
					btnAnswer.disabled = false;
				}else{
					btnFinalize.disabled = false;
					qEl.textContent = 'Ready to finalize.';
					ttsSay('Thanks. Ready to finalize.');
				}
			} catch (error) {
				console.error('DEBUG: Error processing answer:', error);
				appendLog('Error: ' + error.message);
				
				// Show text input as fallback when STT fails
				textInputContainer.style.display = 'block';
				textInput.focus();
			}
		};
		mediaRecorder.start();
		setActive(true);
		console.log('DEBUG: Recording started');
	} catch (error) {
		console.error('DEBUG: Error starting recording:', error);
		appendLog('Error starting recording: ' + error.message);
	}
}

btnStart.addEventListener('click', async ()=>{
	btnStart.disabled = true;
	await startSession();
	await nextQuestion();
});

btnAnswer.addEventListener('click', async ()=>{
	btnAnswer.disabled = true;
	await startRecording();
	setTimeout(()=>{ if(mediaRecorder && mediaRecorder.state === 'recording'){ mediaRecorder.stop(); } }, 15000);
});

btnFinalize.addEventListener('click', async ()=>{
	btnFinalize.disabled = true;
	const data = await finalize();
	appendLog('Summary saved.');
	appendLog(`JSON file: ${data.json_path}`);
	appendLog(`CSV file: ${data.csv_path}`);
	
	// Show download section
	$('#downloadsSection').style.display = 'block';
	$('#jsonPath').textContent = data.json_path;
	$('#csvPath').textContent = data.csv_path;
	
	ttsSay('Summary is ready and saved as both JSON and CSV files. Thank you.');
});

// Add download functionality
$('#downloadCsv').addEventListener('click', async () => {
	const csvPath = $('#csvPath').textContent;
	if (csvPath && csvPath !== '-') {
		try {
			const response = await fetch(`/api/download_csv?path=${encodeURIComponent(csvPath)}`);
			if (response.ok) {
				const blob = await response.blob();
				const url = window.URL.createObjectURL(blob);
				const a = document.createElement('a');
				a.href = url;
				a.download = `session-${sessionId}.csv`;
				document.body.appendChild(a);
				a.click();
				window.URL.revokeObjectURL(url);
				document.body.removeChild(a);
			} else {
				alert('Failed to download CSV file');
			}
		} catch (error) {
			console.error('Download error:', error);
			alert('Error downloading CSV file');
		}
	}
});

$('#downloadJson').addEventListener('click', async () => {
	const jsonPath = $('#jsonPath').textContent;
	if (jsonPath && jsonPath !== '-') {
		try {
			const response = await fetch(`/api/download_json?path=${encodeURIComponent(jsonPath)}`);
			if (response.ok) {
				const blob = await response.blob();
				const url = window.URL.createObjectURL(blob);
				const a = document.createElement('a');
				a.href = url;
				a.download = `session-${sessionId}.json`;
				document.body.appendChild(a);
				a.click();
				window.URL.revokeObjectURL(url);
				document.body.removeChild(a);
			} else {
				alert('Failed to download JSON file');
			}
		} catch (error) {
			console.error('Download error:', error);
			alert('Error downloading JSON file');
		}
	}
});

submitText.addEventListener('click', async ()=>{
	const text = textInput.value.trim();
	if (!text) {
		alert('Please enter your answer');
		return;
	}
	
	submitText.disabled = true;
	textInput.disabled = true;
	
	// Log the text answer directly
	appendLog('You: ' + text);
	
	// Move to next question
	topicIdx++;
	if(topicIdx < topics.length){
		await nextQuestion();
		btnAnswer.disabled = false;
	}else{
		btnFinalize.disabled = false;
		qEl.textContent = 'Ready to finalize.';
		ttsSay('Thanks. Ready to finalize.');
	}
	
	// Reset text input
	textInput.value = '';
	textInputContainer.style.display = 'none';
	textInput.disabled = false;
	submitText.disabled = false;
});

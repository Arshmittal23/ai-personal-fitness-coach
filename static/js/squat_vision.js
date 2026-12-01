/**
 * MediaPipe Pose & Squat Biomechanics Analyzer (Client-Side)
 * Implements Section VII-C & VII-D from Arsh Mittal (2026):
 * "AI PERSONAL FITNESS COACH: AN INTELLIGENT SYSTEM FOR PERSONALIZED WORKOUT,
 *  EXERCISE FORM CORRECTION, AND NUTRITION GUIDANCE"
 */

class SquatVisionAnalyzer {
    constructor(videoElement, canvasElement, options = {}) {
        this.video = videoElement;
        this.canvas = canvasElement;
        this.ctx = canvasElement.getContext('2d');
        this.options = Object.assign({
            confidenceThreshold: 0.65,
            voiceFeedback: true,
            onStatsUpdate: () => {},
            onRepComplete: () => {}
        }, options);

        // Biomechanical State
        this.phase = 'STANDING'; // STANDING, DESCENDING, BOTTOM, ASCENDING
        this.repCount = 0;
        this.correctReps = 0;
        this.totalAttempted = 0;
        this.currentRepMinKneeAngle = 180;
        this.currentRepMaxTrunkAngle = 0;
        this.lastFeedback = "Stand in frame facing camera or slightly angled (45°).";
        this.repHistory = [];

        // Voice Synthesizer
        this.speechQueue = [];
        this.isSpeaking = false;
        this.lastSpokenTime = 0;

        // Camera & MediaPipe instances
        this.camera = null;
        this.pose = null;
        this.isRunning = false;
        this.isSimulating = false;
        this.simulationTimer = null;
    }

    /**
     * Vector dot product and angle calculation:
     * θ = arccos( ((A-B) · (C-B)) / (||A-B|| ||C-B||) )
     */
    calculateAngle(pointA, pointB, pointC) {
        const ab = { x: pointA.x - pointB.x, y: pointA.y - pointB.y };
        const cb = { x: pointC.x - pointB.x, y: pointC.y - pointB.y };

        const dot = (ab.x * cb.x) + (ab.y * cb.y);
        const magAB = Math.hypot(ab.x, ab.y);
        const magCB = Math.hypot(cb.x, cb.y);

        if (magAB === 0 || magCB === 0) return 180;
        let cosine = dot / (magAB * magCB);
        cosine = Math.max(-1, Math.min(1, cosine));
        return (Math.acos(cosine) * 180) / Math.PI;
    }

    calculateTrunkAngle(shoulder, hip) {
        const dx = Math.abs(shoulder.x - hip.x);
        const dy = Math.max(0.001, hip.y - shoulder.y);
        return (Math.atan2(dx, dy) * 180) / Math.PI;
    }

    speak(text, priority = false) {
        if (!this.options.voiceFeedback || !window.speechSynthesis) return;
        const now = Date.now();
        if (!priority && (now - this.lastSpokenTime < 2800)) return; // Throttle voice cues

        window.speechSynthesis.cancel();
        const utterance = new SpeechSynthesisUtterance(text);
        utterance.rate = 1.05;
        utterance.pitch = 1.0;
        window.speechSynthesis.speak(utterance);
        this.lastSpokenTime = now;
    }

    async initMediaPipe() {
        if (typeof Pose === 'undefined') {
            console.error("MediaPipe Pose library not loaded from CDN.");
            return false;
        }

        this.pose = new Pose({
            locateFile: (file) => `https://cdn.jsdelivr.net/npm/@mediapipe/pose/${file}`
        });

        this.pose.setOptions({
            modelComplexity: 1,
            smoothLandmarks: true,
            enableSegmentation: false,
            smoothSegmentation: false,
            minDetectionConfidence: 0.6,
            minTrackingConfidence: 0.6
        });

        this.pose.onResults((results) => this.processPoseResults(results));
        return true;
    }

    async startCamera() {
        if (!this.pose) {
            const initialized = await this.initMediaPipe();
            if (!initialized) return false;
        }

        try {
            if (typeof Camera !== 'undefined') {
                this.camera = new Camera(this.video, {
                    onFrame: async () => {
                        if (this.isRunning && !this.isSimulating) {
                            await this.pose.send({ image: this.video });
                        }
                    },
                    width: 640,
                    height: 480
                });
                await this.camera.start();
                this.isRunning = true;
                this.isSimulating = false;
                this.speak("Camera active. AI Squat Coach is ready.", true);
                return true;
            } else {
                console.warn("MediaPipe Camera util not found, falling back to getUserMedia.");
                const stream = await navigator.mediaDevices.getUserMedia({
                    video: { width: 640, height: 480 }
                });
                this.video.srcObject = stream;
                await this.video.play();
                this.isRunning = true;
                this.runFrameLoop();
                return true;
            }
        } catch (err) {
            console.error("Error accessing webcam:", err);
            return false;
        }
    }

    async runFrameLoop() {
        if (!this.isRunning || this.isSimulating) return;
        if (this.video.readyState >= 2) {
            await this.pose.send({ image: this.video });
        }
        requestAnimationFrame(() => this.runFrameLoop());
    }

    stop() {
        this.isRunning = false;
        if (this.camera && this.camera.stop) {
            this.camera.stop();
        }
        if (this.video.srcObject) {
            const tracks = this.video.srcObject.getTracks();
            tracks.forEach(track => track.stop());
            this.video.srcObject = null;
        }
        if (this.simulationTimer) {
            clearInterval(this.simulationTimer);
            this.simulationTimer = null;
        }
        this.isSimulating = false;
    }

    processPoseResults(results) {
        const { width, height } = this.canvas;
        this.ctx.save();
        this.ctx.clearRect(0, 0, width, height);

        // Draw camera image
        this.ctx.drawImage(results.image, 0, 0, width, height);

        if (!results.poseLandmarks) {
            this.drawBanner("No Person Detected - Stand in Frame", "#ef4444");
            this.ctx.restore();
            return;
        }

        const lm = results.poseLandmarks;

        // Key landmark indices (MediaPipe Pose specification)
        // 11: left_shoulder, 12: right_shoulder
        // 23: left_hip, 24: right_hip
        // 25: left_knee, 26: right_knee
        // 27: left_ankle, 28: right_ankle
        const lShoulder = lm[11], rShoulder = lm[12];
        const lHip = lm[23], rHip = lm[24];
        const lKnee = lm[25], rKnee = lm[26];
        const lAnkle = lm[27], rAnkle = lm[28];

        // Occlusion check
        const critical = [lHip, rHip, lKnee, rKnee, lAnkle, rAnkle];
        const visibleCount = critical.filter(p => (p.visibility || 1) >= this.options.confidenceThreshold).length;

        if (visibleCount < 4) {
            this.drawBanner("Camera Occluded / Step back so legs are visible", "#f59e0b");
            this.ctx.restore();
            return;
        }

        // Calculate Biomechanical Angles
        const leftKneeAngle = this.calculateAngle(lHip, lKnee, lAnkle);
        const rightKneeAngle = this.calculateAngle(rHip, rKnee, rAnkle);
        const avgKneeAngle = (leftKneeAngle + rightKneeAngle) / 2;

        const leftHipAngle = this.calculateAngle(lShoulder, lHip, lKnee);
        const rightHipAngle = this.calculateAngle(rShoulder, rHip, rKnee);
        const avgHipAngle = (leftHipAngle + rightHipAngle) / 2;

        const midShoulder = { x: (lShoulder.x + rShoulder.x) / 2, y: (lShoulder.y + rShoulder.y) / 2 };
        const midHip = { x: (lHip.x + rHip.x) / 2, y: (lHip.y + rHip.y) / 2 };
        const trunkAngle = this.calculateTrunkAngle(midShoulder, midHip);

        const kneeDist = Math.hypot(lKnee.x - rKnee.x, lKnee.y - rKnee.y);
        const hipDist = Math.max(0.001, Math.hypot(lHip.x - rHip.x, lHip.y - rHip.y));
        const kneeHipRatio = kneeDist / hipDist;

        // Phase Transition & Repetition Logic
        this.updateSquatLogic({
            avgKneeAngle,
            avgHipAngle,
            trunkAngle,
            kneeHipRatio,
            leftKneeAngle,
            rightKneeAngle
        });

        // Draw Skeletal Overlay & Angles
        this.renderSkeleton(lm, {
            leftKneeAngle,
            rightKneeAngle,
            trunkAngle,
            avgKneeAngle
        });

        this.ctx.restore();
    }

    updateSquatLogic(metrics) {
        const { avgKneeAngle, avgHipAngle, trunkAngle, kneeHipRatio, leftKneeAngle, rightKneeAngle } = metrics;
        let realtimeCue = "";

        if (this.phase === 'STANDING') {
            if (avgKneeAngle < 155) {
                this.phase = 'DESCENDING';
                this.currentRepMinKneeAngle = avgKneeAngle;
                this.currentRepMaxTrunkAngle = trunkAngle;
            } else {
                realtimeCue = "Ready - begin squat when ready.";
            }
        } else if (this.phase === 'DESCENDING') {
            this.currentRepMinKneeAngle = Math.min(this.currentRepMinKneeAngle, avgKneeAngle);
            this.currentRepMaxTrunkAngle = Math.max(this.currentRepMaxTrunkAngle, trunkAngle);

            if (avgKneeAngle <= 95) {
                this.phase = 'BOTTOM';
                this.speak("Parallel reached, drive up!");
            } else if (avgKneeAngle > this.currentRepMinKneeAngle + 12) {
                this.phase = 'ASCENDING';
            } else {
                realtimeCue = "Descending... keep chest proud.";
            }
        } else if (this.phase === 'BOTTOM') {
            this.currentRepMinKneeAngle = Math.min(this.currentRepMinKneeAngle, avgKneeAngle);
            this.currentRepMaxTrunkAngle = Math.max(this.currentRepMaxTrunkAngle, trunkAngle);

            if (avgKneeAngle > 110) {
                this.phase = 'ASCENDING';
            } else {
                realtimeCue = "Deep position! Push through midfoot.";
            }
        } else if (this.phase === 'ASCENDING') {
            if (avgKneeAngle >= 160) {
                // Completed Repetition!
                this.phase = 'STANDING';
                this.repCount++;
                this.totalAttempted++;

                // Form Evaluation Rules
                const issues = [];
                if (this.currentRepMinKneeAngle > 105) {
                    issues.push("Shallow depth (aim for thighs parallel)");
                }
                if (this.currentRepMaxTrunkAngle > 42) {
                    issues.push("Excessive forward lean (keep chest lifted)");
                }
                if (kneeHipRatio < 0.85) {
                    issues.push("Knee cave detected (drive knees out)");
                }
                if (Math.abs(leftKneeAngle - rightKneeAngle) > 18) {
                    issues.push("Asymmetrical leg drive");
                }

                const isClean = issues.length === 0;
                if (isClean) {
                    this.correctReps++;
                    this.lastFeedback = "Clean repetition! Excellent form.";
                    this.speak(`Rep ${this.repCount}. Great form!`, true);
                } else {
                    this.lastFeedback = `Rep ${this.repCount} Feedback: ` + issues.join("; ");
                    this.speak(`Rep ${this.repCount}. ${issues[0]}`, true);
                }

                const repData = {
                    repNumber: this.repCount,
                    minKneeDepth: Math.round(this.currentRepMinKneeAngle),
                    maxTrunkLean: Math.round(this.currentRepMaxTrunkAngle),
                    isClean: isClean,
                    feedback: issues
                };
                this.repHistory.push(repData);
                this.options.onRepComplete(repData);
            } else {
                realtimeCue = "Ascending... squeeze glutes.";
            }
        }

        const accuracyPct = Math.round((this.correctReps / Math.max(1, this.totalAttempted)) * 100);

        this.options.onStatsUpdate({
            repCount: this.repCount,
            cleanReps: this.correctReps,
            phase: this.phase,
            accuracyPct,
            avgKneeAngle: Math.round(avgKneeAngle),
            trunkAngle: Math.round(trunkAngle),
            realtimeCue: realtimeCue || this.lastFeedback,
            lastFeedback: this.lastFeedback
        });
    }

    renderSkeleton(lm, angles) {
        const { width, height } = this.canvas;
        const connections = [
            [11, 12], // shoulders
            [11, 23], [12, 24], // torso sides
            [23, 24], // hips
            [23, 25], [24, 26], // thighs
            [25, 27], [26, 28]  // shins
        ];

        // Draw Connections
        this.ctx.lineWidth = 4;
        for (const [startIdx, endIdx] of connections) {
            const p1 = lm[startIdx];
            const p2 = lm[endIdx];
            if ((p1.visibility || 1) > 0.5 && (p2.visibility || 1) > 0.5) {
                this.ctx.beginPath();
                this.ctx.moveTo(p1.x * width, p1.y * height);
                this.ctx.lineTo(p2.x * width, p2.y * height);

                // Highlight knees red if too shallow or bad valgus
                if ((startIdx === 23 && endIdx === 25) || (startIdx === 24 && endIdx === 26)) {
                    this.ctx.strokeStyle = angles.avgKneeAngle <= 100 ? "#22c55e" : "#3b82f6";
                } else {
                    this.ctx.strokeStyle = "#06b6d4";
                }
                this.ctx.stroke();
            }
        }

        // Draw Key Joint Nodes
        [11, 12, 23, 24, 25, 26, 27, 28].forEach(idx => {
            const p = lm[idx];
            if ((p.visibility || 1) > 0.5) {
                this.ctx.beginPath();
                this.ctx.arc(p.x * width, p.y * height, 7, 0, 2 * Math.PI);
                this.ctx.fillStyle = (idx === 25 || idx === 26) ? "#eab308" : "#ffffff";
                this.ctx.fill();
                this.ctx.lineWidth = 2;
                this.ctx.strokeStyle = "#0f172a";
                this.ctx.stroke();
            }
        });

        // Overlay Knee Angle Label
        const lKnee = lm[25];
        if (lKnee && (lKnee.visibility || 1) > 0.5) {
            this.drawAngleBadge(
                `${Math.round(angles.avgKneeAngle)}°`,
                lKnee.x * width + 15,
                lKnee.y * height,
                angles.avgKneeAngle <= 100 ? "#16a34a" : "#2563eb"
            );
        }

        // Overlay Phase Badge
        this.drawPhaseBadge(this.phase);
    }

    drawAngleBadge(text, x, y, bgColor) {
        this.ctx.save();
        this.ctx.font = "bold 14px Inter, system-ui, sans-serif";
        const textWidth = this.ctx.measureText(text).width;
        this.ctx.fillStyle = bgColor;
        this.ctx.beginPath();
        this.ctx.roundRect(x - 5, y - 14, textWidth + 10, 20, 4);
        this.ctx.fill();

        this.ctx.fillStyle = "#ffffff";
        this.ctx.fillText(text, x, y);
        this.ctx.restore();
    }

    drawPhaseBadge(phase) {
        this.ctx.save();
        this.ctx.font = "bold 15px Inter, system-ui, sans-serif";
        const text = `Phase: ${phase}`;
        const colorMap = {
            'STANDING': '#3b82f6',
            'DESCENDING': '#eab308',
            'BOTTOM': '#22c55e',
            'ASCENDING': '#a855f7'
        };
        const color = colorMap[phase] || '#64748b';

        this.ctx.fillStyle = "rgba(15, 23, 42, 0.85)";
        this.ctx.beginPath();
        this.ctx.roundRect(16, 16, 170, 36, 8);
        this.ctx.fill();

        this.ctx.fillStyle = color;
        this.ctx.beginPath();
        this.ctx.arc(32, 34, 6, 0, 2 * Math.PI);
        this.ctx.fill();

        this.ctx.fillStyle = "#ffffff";
        this.ctx.fillText(text, 46, 39);
        this.ctx.restore();
    }

    drawBanner(text, bgColor) {
        this.ctx.save();
        this.ctx.fillStyle = bgColor;
        this.ctx.fillRect(0, 0, this.canvas.width, 36);
        this.ctx.fillStyle = "#ffffff";
        this.ctx.font = "bold 14px Inter, system-ui, sans-serif";
        this.ctx.textAlign = "center";
        this.ctx.fillText(text, this.canvas.width / 2, 23);
        this.ctx.restore();
    }

    /**
     * Interactive Simulation Mode:
     * Generates simulated squat landmark coordinates allowing full demonstration
     * of all biomechanical algorithms even without a webcam!
     */
    startSimulation() {
        this.stop();
        this.isSimulating = true;
        this.isRunning = true;
        let t = 0;
        let simCycle = 0;

        this.speak("Starting Squat Simulation Mode.", true);

        this.simulationTimer = setInterval(() => {
            t += 0.08;
            // Generate periodic squat knee flexion
            // Phase cycle: 0 -> pi -> 2pi
            const progress = (Math.sin(t) + 1) / 2; // 0 to 1
            const kneeAngle = 170 - (progress * 85); // 170° down to 85° (deep parallel)
            const trunkAngle = 10 + (progress * 25); // 10° to 35°
            const kneeHipRatio = 1.05 - (progress * 0.1);

            // Render simulated synthetic skeleton on canvas
            const width = this.canvas.width;
            const height = this.canvas.height;
            this.ctx.fillStyle = "#0f172a";
            this.ctx.fillRect(0, 0, width, height);

            // Synthetic Landmarks
            const hipY = 0.5 + (progress * 0.12);
            const kneeY = 0.68 + (progress * 0.06);
            const ankleY = 0.88;

            const simLandmarks = [
                {}, {}, {}, {}, {}, {}, {}, {}, {}, {}, {},
                { x: 0.44, y: 0.28, visibility: 0.99 }, // 11 l_sh
                { x: 0.56, y: 0.28, visibility: 0.99 }, // 12 r_sh
                {}, {}, {}, {}, {}, {}, {}, {}, {},
                { x: 0.45, y: hipY, visibility: 0.99 }, // 23 l_hip
                { x: 0.55, y: hipY, visibility: 0.99 }, // 24 r_hip
                { x: 0.43, y: kneeY, visibility: 0.99 }, // 25 l_knee
                { x: 0.57, y: kneeY, visibility: 0.99 }, // 26 r_knee
                { x: 0.44, y: ankleY, visibility: 0.99 }, // 27 l_ank
                { x: 0.56, y: ankleY, visibility: 0.99 }  // 28 r_ank
            ];

            this.updateSquatLogic({
                avgKneeAngle: kneeAngle,
                avgHipAngle: 180 - (progress * 80),
                trunkAngle: trunkAngle,
                kneeHipRatio: kneeHipRatio,
                leftKneeAngle: kneeAngle,
                rightKneeAngle: kneeAngle
            });

            this.renderSkeleton(simLandmarks, {
                leftKneeAngle: kneeAngle,
                rightKneeAngle: kneeAngle,
                trunkAngle: trunkAngle,
                avgKneeAngle: kneeAngle
            });

            // Sim watermark
            this.ctx.fillStyle = "#38bdf8";
            this.ctx.font = "12px monospace";
            this.ctx.fillText("SIMULATION MODE ACTIVE (SYNTHETIC POSES)", 16, height - 16);

        }, 50);
    }

    resetSession() {
        this.phase = 'STANDING';
        this.repCount = 0;
        this.correctReps = 0;
        this.totalAttempted = 0;
        this.currentRepMinKneeAngle = 180;
        this.currentRepMaxTrunkAngle = 0;
        this.repHistory = [];
        this.lastFeedback = "Session reset. Ready for set 1.";
    }
}

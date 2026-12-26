package com.harborlight.desk;

import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api")
public class StudioController {
    private final StudioService studio;

    public StudioController(StudioService studio) { this.studio = studio; }

    @GetMapping("/health")
    public Map<String, Object> health() {
        return Map.of("status", "ok", "service", "harborlight-desk", "release", "1.4.0");
    }

    @GetMapping("/rooms")
    public List<Room> rooms() { return studio.rooms(); }

    @GetMapping("/reservations")
    public List<Reservation> reservations(@RequestParam(required = false) String date) { return studio.list(date); }

    @PostMapping("/reservations")
    public ResponseEntity<Reservation> create(@RequestBody StudioService.CreateDto body) {
        return ResponseEntity.status(HttpStatus.CREATED).body(studio.create(body));
    }

    @PostMapping("/reservations/{id}/cancel")
    public Reservation cancel(@PathVariable("id") long id) { return studio.cancel(id); }

    @GetMapping("/report")
    public StudioService.Summary report(@RequestParam(required = false) String date) { return studio.report(date); }

    @ExceptionHandler(ApiException.class)
    public ResponseEntity<Map<String, Object>> apiError(ApiException ex) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("error", ex.code());
        out.put("message", ex.getMessage());
        out.put("status", ex.status().value());
        return ResponseEntity.status(ex.status()).body(out);
    }

    @ExceptionHandler(HttpMessageNotReadableException.class)
    public ResponseEntity<Map<String, Object>> unreadable(HttpMessageNotReadableException ex) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("error", "INVALID_BODY");
        out.put("message", "Malformed or missing JSON reservation body");
        out.put("status", 400);
        return ResponseEntity.badRequest().body(out);
    }
}

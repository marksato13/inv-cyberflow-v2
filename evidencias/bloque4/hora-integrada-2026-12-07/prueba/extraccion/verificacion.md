# Verificación V2

Esquema: True. Sin futuro: True. Paridad motor: True.
Filas verificadas: 40/2142. Copias quitadas: 998132.
Paquetes descartados: 1248842.

| # | Columna | Fórmula del código | Unidad | Denominador | Ventana s | Sin datos |
|---:|---|---|---|---|---:|---|
| 1 | packet_rate_10s | `packet_count / 10.0` | packets_per_second | `10.0` | 10 | 0 |
| 2 | byte_rate_10s | `total_bytes / 10.0` | ip_bytes_per_second | `10.0` | 10 | 0 |
| 3 | mean_ip_len_10s | `safe_ratio(total_bytes, packet_count)` | bytes | `packet_count` | 10 | 0 |
| 4 | large_ip_ratio_10s | `safe_ratio(sum((500 <= item.ip_length <= 1500 for item in p10)), packet_count)` | ratio | `packet_count` | 10 | 0 |
| 5 | unique_dst_ip_ratio_30s | `safe_ratio(len({item.peer_ip for item in attempts30}), len(attempts30))` | ratio | `len(attempts30)` | 30 | 0 |
| 6 | icmp_ratio_10s | `safe_ratio(sum((item.protocol == 1 for item in p10)), packet_count)` | ratio | `packet_count` | 10 | 0 |
| 7 | flow_attempt_rate_10s | `len(attempts10) / 10.0` | attempts_per_second | `10.0` | 10 | 0 |
| 8 | syn_rate_10s | `syn_count / 10.0` | syn_per_second | `10.0` | 10 | 0 |
| 9 | syn_completion_ratio_10s | `safe_ratio(min(syn_count, syn_ack_count), syn_count)` | ratio | `syn_count` | 10 | 0 |
| 10 | rst_ratio_10s | `safe_ratio(sum((item.rst for item in tcp10)), len(tcp10))` | ratio | `len(tcp10)` | 10 | 0 |
| 11 | unique_dst_port_ratio_30s | `safe_ratio(len({item.target_port for item in transport_attempts30}), len(transport_attempts30))` | ratio | `len(transport_attempts30)` | 30 | 0 |
| 12 | http_error_ratio_60s | `safe_ratio(sum((item.error for item in http_all60)), len(http_all60))` | ratio | `len(http_all60)` | 60 | 0 |
| 13 | dns_nxdomain_ratio_60s | `min(1.0, safe_ratio(len(dns_nxdomain60), len(dns_query60)))` | ratio | `len(dns_query60)` | 60 | 0 |
| 14 | tls_session_rate_60s | `tls_session_count / 60.0` | sessions_per_second | `60.0` | 60 | 0 |
| 15 | ttl_mean_10s | `mean([float(item.ttl) for item in p10])` | ip_ttl_mean | `cantidad de valores de [float(item.ttl) for item in p10]` | 10 | 0 |
| 16 | fragment_ratio_10s | `safe_ratio(sum((item.fragmented for item in p10)), packet_count)` | ratio | `packet_count` | 10 | 0 |
| 17 | protocol_diversity_30s | `safe_ratio(len({item.protocol for item in p30}), len(p30))` | ratio | `len(p30)` | 30 | 0 |
| 18 | tcp_retransmission_ratio_10s | `safe_ratio(sum((item.retransmission for item in tcp_data10)), len(tcp_data10))` | ratio | `len(tcp_data10)` | 10 | 0 |
| 19 | flow_duration_mean_30s | `mean(list(flow_groups.values()))` | seconds | `cantidad de valores de list(flow_groups.values())` | 30 | 0 |
| 20 | tx_rx_byte_ratio_30s | `safe_ratio(tx_bytes, tx_bytes + rx_bytes)` | ratio | `tx_bytes + rx_bytes` | 30 | 0 |
| 21 | http_request_rate_60s | `len(http_all60) / 60.0` | requests_per_second | `60.0` | 60 | 0 |
| 22 | http_method_entropy_60s | `shannon_entropy_bits([item.method for item in http_all60])` | bits | `cantidad de valores de [item.method for item in http_all60]` | 60 | 0 |
| 23 | http_auth_failure_ratio_60s | `safe_ratio(sum((item.status in (401, 403) for item in http_all60)), len(http_all60))` | ratio | `len(http_all60)` | 60 | 0 |
| 24 | dns_query_rate_60s | `len(dns_query60) / 60.0` | queries_per_second | `60.0` | 60 | 0 |
| 25 | unique_dns_name_ratio_60s | `min(1.0, safe_ratio(len({item.dns_name for item in dns_query60 if item.dns_name}), len(dns_query60)))` | ratio | `len(dns_query60)` | 60 | 0 |
| 26 | tls_handshake_failure_ratio_60s | `safe_ratio(sum((item.tls_incomplete for item in tls60)), len(tls60))` | ratio | `len(tls60)` | 60 | 0 |
| 27 | tls_version_ratio_60s | `safe_ratio(sum(('1.3' in item.tls_version for item in tls_version_known)), len(tls_version_known))` | ratio | `len(tls_version_known)` | 60 | 0 |
| 28 | http_status_5xx_ratio_60s | `safe_ratio(sum((500 <= item.status <= 599 for item in http_all60)), len(http_all60))` | ratio | `len(http_all60)` | 60 | 0 |

## Constantes

- icmp_ratio_10s: 0.0; sin actividad observable o tráfico homogéneo en esta población
- http_error_ratio_60s: 0.0; sin eventos EVE de ese tipo o sin señal en los perfiles
- dns_nxdomain_ratio_60s: 0.0; sin eventos EVE de ese tipo o sin señal en los perfiles
- fragment_ratio_10s: 0.0; sin actividad observable o tráfico homogéneo en esta población
- tcp_retransmission_ratio_10s: 0.0; sin actividad observable o tráfico homogéneo en esta población
- http_auth_failure_ratio_60s: 0.0; sin eventos EVE de ese tipo o sin señal en los perfiles
- tls_handshake_failure_ratio_60s: 0.0; sin eventos EVE de ese tipo o sin señal en los perfiles
- http_status_5xx_ratio_60s: 0.0; sin eventos EVE de ese tipo o sin señal en los perfiles

## Filas por IP y bloque

- 10.10.20.21 / 0: 414
- 10.10.20.22 / 0: 357
- 10.10.20.23 / 0: 321
- 10.10.20.24 / 0: 361
- 10.10.20.25 / 0: 340
- 10.10.20.26 / 0: 349
